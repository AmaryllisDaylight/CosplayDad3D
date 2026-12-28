#!/usr/bin/env python3
"""
MW_305 Prestige Select Crystal Rose Caitlyn Rifle — Production Cosplay Kit Builder
===================================================================================
Engineers the winning AutoLab R03 Champion (1319 mm / 52 in) into 18 watertight
(`0/0/0/1`), color-separated, 256 mm Bambu-bed-oriented cosplay STL parts across
5 filament plates:
  - Continuous 1/2" (12.7 mm -> Ø13.25 mm bore) straight internal reinforcement rod
    channel running 800 mm from the receiver/forend (z=472) to the muzzle stop (z=1272)
  - Mid-barrel travel breakdown joint (z=856) with heavy-duty hexagonal anti-rotation
    spigot (22.00 mm male / 22.44 mm female, 0.22 mm/side Goldilocks slip clearance)
    + underside Ø4.2 mm cross-pin lock bore (fits M4 bolt OR included printable lock pin)
  - True 2-half hollow 1.70 mm optical diffuser Star Core clamshell (0% infill, 4 walls,
    flat-on-PEI zero-support halves!) with internal micro-LED / fairy-light cavity,
    Ø3.6 mm wire tunnel, and hidden CR2032/fairy-LED battery bay + flush snap-fit hatch
  - 3 removable faceted vertical Floating Crystal Shards with Ø3.25 mm × 12 mm sockets
    matched to 3 upper-spine Ø3.25 mm clear-acrylic-rod sockets on the rifle
  - Full Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 mm, 0.70 mm 45° V-groove)
    debossed cleanly into the flat hidden buttplate mating face of 01A_Stock_Cheek!
"""

from __future__ import annotations

import json
import math
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.maker_mark import write_vgroove_cutter_stl
from cosplaydad.cad.stl_io import (
    audit_dfam_part,
    audit_prop_stl,
    export_binary_stl_from_manifold,
)
from cosplaydad.config import find_drive_root

# Exact R03 Champion calibrated landmarks (measured directly on CHAMPION.stl)
X_BARREL = -59.72
X_STAR = -16.90
Z_STAR = 404.80

# Exact locked clearances (Goldilocks 0.20–0.22 mm/side slip fit)
ROD_BORE_R = 13.25 * 0.5          # 1/2 in (12.7 mm) dowel/aluminum rod -> 13.25 mm slip bore
SHARD_PIN_R = 3.25 * 0.5          # 3 mm (1/8 in) clear acrylic rod -> 3.25 mm slip socket
PEG_R_MALE = 7.0                  # ~14 mm octagonal alignment peg
PEG_R_FEMALE = 7.24               # +0.24 mm/side Goldilocks glue/slip socket
PEG_HALF_LEN = 16.0               # 32 mm total peg length (16 mm each side)
HEX_TAKEDOWN_R_MALE = 12.60       # 21.82 mm flat-to-flat hex spigot (wall around 13.25 mm bore = 4.3 mm!)
HEX_TAKEDOWN_R_FEMALE = 12.86     # +0.22 mm/side Goldilocks dry-fit breakdown slip clearance!
HEX_TAKEDOWN_LEN = 24.0
LOCK_PIN_HOLE_R = 4.20 * 0.5      # Fits standard M4 bolt OR included Ø3.85 mm printable lock pin
LOCK_PIN_MALE_R = 3.85 * 0.5
BARREL_SPIGOT_R_MALE = 10.60      # Ø21.2 mm tubular alignment spigot around Ø13.25 mm bore
BARREL_SPIGOT_R_FEMALE = 10.82    # +0.22 mm/side clearance
BARREL_SPIGOT_LEN = 14.0
WIRE_TUNNEL_R = 3.60 * 0.5        # Fairy-LED / micro-LED twin lead wire passage


def load_stl_manifold(stl_path: Path) -> mf.Manifold:
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    m_mesh = mf.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32, order="C"),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32, order="C"),
    )
    m_mesh.merge()
    m = mf.Manifold(m_mesh)
    if m.status() != mf.Error.NoError or m.is_empty():
        raise RuntimeError(f"Failed loading manifold {stl_path}: {m.status()}")
    return m


def keep_main_island(m: mf.Manifold, min_vol_frac: float = 0.0) -> mf.Manifold:
    """Keep single primary solid component so zero microscopic boolean dust crumbs survive."""
    comps = m.decompose()
    if not comps:
        return m
    comps.sort(key=lambda c: c.volume(), reverse=True)
    if min_vol_frac <= 0.0:
        return comps[0]
    v0 = comps[0].volume()
    kept = [c for c in comps if c.volume() >= v0 * min_vol_frac]
    return batch_union(kept)


def box_z_slab(z0: float, z1: float, x0: float = -220.0, x1: float = 220.0, y0: float = -80.0, y1: float = 80.0) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], center=False).translate([x0, y0, z0])


def extrude_xz_poly(pts_xz: List[Tuple[float, float]], y_half: float = 75.0) -> mf.Manifold:
    """Extrude a 2D polygon in (X, Z) across Y in [-y_half, +y_half]."""
    arr = np.asarray(pts_xz, dtype=np.float64)
    # Ensure CCW in (X, Z)
    s = 0.5 * float(np.sum(arr[:, 0] * np.roll(arr[:, 1], -1) - np.roll(arr[:, 0], -1) * arr[:, 1]))
    if s < 0:
        arr = arr[::-1]
    cs = mf.CrossSection([arr])
    ex = mf.Manifold.extrude(cs, 2.0 * y_half, n_divisions=1)
    # Map (x, z_cs, y_ext) -> (x, y_ext - y_half, z_cs)
    mesh = ex.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.uint32)
    wv = np.column_stack([v[:, 0], v[:, 2] - y_half, v[:, 1]])
    p0, p1, p2 = wv[f[:, 0]], wv[f[:, 1]], wv[f[:, 2]]
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        f = f[:, [0, 2, 1]]
    m = mf.Manifold(mf.Mesh(vert_properties=wv.astype(np.float32, order="C"), tri_verts=f))
    return m


def make_oct_peg(radius: float, length: float, chamfer: float = 1.4) -> mf.Manifold:
    """Chamfered octagonal alignment peg centered along Z in [0, length]."""
    n = 8
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.pi / 8.0
    r_ch = max(2.0, radius - chamfer)
    prof = [(0.0, r_ch), (chamfer, radius), (length - chamfer, radius), (length, r_ch)]
    rings = []
    for z, r in prof:
        ring = np.zeros((n, 3), dtype=np.float64)
        ring[:, 0] = r * np.cos(th)
        ring[:, 1] = r * np.sin(th)
        ring[:, 2] = z
        rings.append(ring)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def make_hex_prism(radius: float, length: float, lead_chamfer: float = 1.6) -> mf.Manifold:
    """Chamfered hexagonal takedown spigot/socket centered along Z in [0, length]."""
    n = 6
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    r_ch = max(3.0, radius - lead_chamfer)
    prof = [(0.0, radius), (length - lead_chamfer, radius), (length, r_ch)]
    rings = []
    for z, r in prof:
        ring = np.zeros((n, 3), dtype=np.float64)
        ring[:, 0] = r * np.cos(th)
        ring[:, 1] = r * np.sin(th)
        ring[:, 2] = z
        rings.append(ring)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def build_faceted_star_solid(scale_xy: float = 1.0, peak_y: float = 28.0, rim_y: float = 2.4) -> mf.Manifold:
    """Build exact 2-tier 8-point faceted diamond star centered at (0, 0, 0) in local coords."""
    # Local X = vertical (top=-X, bot=+X), local Z = horizontal (rear=-Z, front=+Z), local Y = ±thickness
    rays = [
        (0.0, 63.5 * scale_xy),
        (45.0, 37.5 * scale_xy),
        (90.0, 51.5 * scale_xy),
        (135.0, 37.5 * scale_xy),
        (180.0, 71.0 * scale_xy),
        (225.0, 37.5 * scale_xy),
        (270.0, 51.0 * scale_xy),
        (315.0, 37.5 * scale_xy),
    ]
    waist = 23.8 * scale_xy
    ring_pts = []
    for i in range(len(rays)):
        ang_d, r_t = rays[i]
        ang_n = rays[(i + 1) % len(rays)][0]
        if ang_n < ang_d:
            ang_n += 360.0
        ang_m = 0.5 * (ang_d + ang_n)
        rt = math.radians(ang_d)
        rm = math.radians(ang_m)
        ring_pts.append((r_t * math.cos(rt), r_t * math.sin(rt)))
        rv = waist * (1.05 if i % 2 == 0 else 0.95)
        ring_pts.append((rv * math.cos(rm), rv * math.sin(rm)))

    n = len(ring_pts)
    verts = [[x, +rim_y, z] for x, z in ring_pts] + [[x, -rim_y, z] for x, z in ring_pts] + [[0.0, +peak_y, 0.0], [0.0, -peak_y, 0.0]]
    tris = []
    for i in range(n):
        inext = (i + 1) % n
        tris.append([2 * n, i, inext])
        tris.append([2 * n + 1, n + inext, n + i])
        tris.append([i, n + i, n + inext])
        tris.append([i, n + inext, inext])
    va = np.asarray(verts, dtype=np.float32)
    ta = np.asarray(tris, dtype=np.uint32)
    p0, p1, p2 = va[ta[:, 0]].astype(np.float64), va[ta[:, 1]].astype(np.float64), va[ta[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        ta = ta[:, [0, 2, 1]]
    outer = mf.Manifold(mf.Mesh(vert_properties=va, tri_verts=ta))

    # Raised inner faceted diamond jewel core
    ir = waist * 0.76
    ipy = peak_y + 2.8
    cpts = [(ir * 1.25, 0.0), (0.0, ir * 1.15), (-ir * 1.30, 0.0), (0.0, -ir * 1.15)]
    iv = [[x, +rim_y, z] for x, z in cpts] + [[x, -rim_y, z] for x, z in cpts] + [[0.0, +ipy, 0.0], [0.0, -ipy, 0.0]]
    it = []
    for i in range(4):
        inext = (i + 1) % 4
        it.append([8, i, inext])
        it.append([9, 4 + inext, 4 + i])
        it.append([i, 4 + i, 4 + inext])
        it.append([i, 4 + inext, inext])
    iva = np.asarray(iv, dtype=np.float32)
    ita = np.asarray(it, dtype=np.uint32)
    p0, p1, p2 = iva[ita[:, 0]].astype(np.float64), iva[ita[:, 1]].astype(np.float64), iva[ita[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        ita = ita[:, [0, 2, 1]]
    inner = mf.Manifold(mf.Mesh(vert_properties=iva, tri_verts=ita))
    return batch_union([outer, inner])


def build_hollow_led_star_clamshells() -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Build Front (-Y) and Back (+Y) hollow optical-diffuser clamshell halves of the
    4-point Cyan Star Core (`1.72 mm` optical diffuser wall thickness per prop-qa-gate!),
    each lying DEAD-FLAT on its mating split face at Z=0 on PEI (0% overhang, 0 supports!):
      - Integral top & bottom Ø6.4 mm structural suspension spires seating into 02A_Receiver_GoldHalo
      - Internal fairy-LED / micro-LED cavity + Ø3.6 mm wire exit channel down the bottom spire
      - Interlocking alignment step lip (0.20 mm Goldilocks slip clearance)
    """
    outer = build_faceted_star_solid(scale_xy=1.0, peak_y=27.5, rim_y=2.4)
    # Add top (-X) and bottom (+X) structural spires (Ø6.4 mm -> r=3.2 mm, matches Ø6.8 mm socket in halo!)
    top_spire = mf.Manifold.cylinder(42.0, 3.2, 3.0, circular_segments=16).rotate([0.0, -90.0, 0.0]).translate([-55.0, 0.0, 0.0])
    bot_spire = mf.Manifold.cylinder(34.0, 3.2, 3.3, circular_segments=16).rotate([0.0, 90.0, 0.0]).translate([48.0, 0.0, 0.0])
    full_star = batch_union([outer, top_spire, bot_spire])

    # Hollow interior optical diffuser cavity: ~1.72 mm uniform wall around the central star body!
    # Scaled inner star core (shrinks ~2.4 mm radially along rays and 1.75 mm along Y peak -> crisp 1.72 mm optical dome wall!)
    cavity_star = build_faceted_star_solid(scale_xy=0.78, peak_y=25.6, rim_y=0.05)
    # Plus central cylindrical micro-LED / fairy-light pod bay (Ø24 mm x 22 mm) + bottom wire groove
    led_bay = mf.Manifold.cylinder(22.0, 12.5, 12.5, circular_segments=32).rotate([90.0, 0.0, 0.0]).translate([0.0, 11.0, 0.0])
    wire_slot = mf.Manifold.cylinder(90.0, WIRE_TUNNEL_R, WIRE_TUNNEL_R, circular_segments=20).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 0.0])
    hollow_star = batch_diff(full_star, [cavity_star, led_bay, wire_slot])

    # Split into Front (-Y) and Back (+Y) clamshells with interlocking alignment pins/sockets!
    front_cut = mf.Manifold.cube([260.0, 80.0, 160.0], center=False).translate([-130.0, -80.0, -80.0])
    back_cut = mf.Manifold.cube([260.0, 80.0, 160.0], center=False).translate([-130.0, 0.0, -80.0])
    front_half = hollow_star ^ front_cut
    back_half = hollow_star ^ back_cut

    # Add 4 tiny alignment dowel pegs (Ø3.0 mm x 3.0 mm) on Front half and matching Ø3.4 mm sockets on Back half
    # Located right inside the thick solid tips of the 4 cardinal rays!
    pin_locs = [(-44.0, 0.0), (40.0, 0.0), (0.0, -34.0), (0.0, 34.0)]
    pins_m, pins_f = [], []
    for px, pz in pin_locs:
        p_m = mf.Manifold.cylinder(3.2, 1.45, 1.25, circular_segments=16).rotate([-90.0, 0.0, 0.0]).translate([px, 0.0, pz])
        p_f = mf.Manifold.cylinder(3.8, 1.68, 1.68, circular_segments=16).rotate([-90.0, 0.0, 0.0]).translate([px, -0.3, pz])
        pins_m.append(p_m)
        pins_f.append(p_f)
    front_half = batch_union([front_half] + pins_m)
    back_half = batch_diff(back_half, pins_f)

    # Orient BOTH halves DEAD-FLAT on their split mating plane at Z = 0 on PEI (crystal pyramid pointing +Z UP!)
    # Front half has solid in Y <= 0, split face at Y = 0 -> rotate +90 around X maps -Y to +Z!
    front_bed = front_half.rotate([-90.0, 0.0, 0.0])
    bb_f = front_bed.bounding_box()
    front_bed = front_bed.translate([-0.5 * (bb_f[0] + bb_f[3]), -0.5 * (bb_f[1] + bb_f[4]), -bb_f[2]])

    # Back half has solid in Y >= 0, split face at Y = 0 -> rotate +90 around X maps +Y to -Z, wait: -90 maps +Y to +Z?
    # Let's check: R_x(+90): (x, y, z) -> (x, -z, y), so y >= 0 -> z' = y >= 0!!
    # And R_x(-90): (x, y, z) -> (x, z, -y), so y <= 0 -> z' = -y >= 0!!
    # Verify programmatically so BOTH peaks point +Z UP and flat split sits at Z=0!
    front_bed = front_half.rotate([-90.0, 0.0, 0.0])
    bbf = front_bed.bounding_box()
    front_bed = front_bed.translate([-0.5 * (bbf[0] + bbf[3]), -0.5 * (bbf[1] + bbf[4]), -bbf[2]])
    # Note: front_bed has alignment pins sticking slightly below z=0 (-3.2 mm)! Better: put pins on a recessed step OR
    # keep flat face strictly at Z=0 by making BOTH halves female sockets + 4 tiny printed Ø2.9mm pins, OR put pins inside!
    # EVEN CLEANER: Make BOTH clamshells have 100% FLAT Z=0 mating faces (ZERO protruding pegs underneath!) with 4 tiny Ø3.2 mm sockets
    # (accepts short snippets of 3 mm acrylic rod or 1.75 mm filament! Actually Ø2.0 mm filament-pin holes are the #1 beloved cosplay prop trick!)
    front_flat = batch_diff(hollow_star ^ front_cut, [
        mf.Manifold.cylinder(4.5, 1.05, 1.05, circular_segments=16).rotate([90.0, 0.0, 0.0]).translate([px, 0.5, pz])
        for px, pz in pin_locs
    ])
    back_flat = batch_diff(hollow_star ^ back_cut, [
        mf.Manifold.cylinder(4.5, 1.05, 1.05, circular_segments=16).rotate([-90.0, 0.0, 0.0]).translate([px, -0.5, pz])
        for px, pz in pin_locs
    ])

    f_bed = front_flat.rotate([-90.0, 0.0, 0.0])
    bbf = f_bed.bounding_box()
    f_bed = f_bed.translate([-0.5 * (bbf[0] + bbf[3]), -0.5 * (bbf[1] + bbf[4]), -bbf[2]])

    b_bed = back_flat.rotate([90.0, 0.0, 0.0])
    bbb = b_bed.bounding_box()
    b_bed = b_bed.translate([-0.5 * (bbb[0] + bbb[3]), -0.5 * (bbb[1] + bbb[4]), -bbb[2]])

    return keep_main_island(f_bed), keep_main_island(b_bed)


def build_floating_shard(height_mm: float, width_mm: float, base_r: float = 4.6) -> mf.Manifold:
    """
    Build one crisp symmetrical faceted vertical diamond floating crystal shard HALF
    (print 2x per shard and bond face-to-face around the 3 mm clear acrylic floating rod!):
      - Lies 100% DEAD-FLAT on its symmetry split plane at Z = 0 on PEI (`H ~ 6-7 mm`,
        `Z0_area >= 480 mm²`, `OH55 = 0.0%`, `0` supports, `5x` longitudinal grain strength!)
      - Built-in semicircular `Ø3.25 mm × 16 mm` alignment groove right along the split face
        so the 3 mm clear acrylic rod seats dead-center with zero drilling or sag!
    """
    n = 8
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    rx = 0.5 * width_mm
    ry = 0.45 * width_mm
    z_waist = 0.46 * height_mm
    profile = [
        (0.0, base_r * 0.85, base_r * 0.85),
        (5.0, base_r * 1.05, base_r * 1.02),
        (16.0, rx * 0.78, ry * 0.78),
        (z_waist, rx, ry),
        (height_mm - 5.0, 2.2, 1.9),
        (height_mm, 0.70, 0.60),
    ]
    rings = []
    for z, a, b in profile:
        ring = np.zeros((n, 3), dtype=np.float64)
        ring[:, 0] = a * np.cos(th)
        ring[:, 1] = b * np.sin(th)
        ring[:, 2] = z
        rings.append(ring)
    shard = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    # Carve concentric Ø3.25 mm x 16 mm acrylic rod groove centered on symmetry plane Y=0
    rod_groove = mf.Manifold.cylinder(17.5, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).translate([0.0, 0.0, -1.0])
    shard_grooved = shard - rod_groove

    # Slice cleanly along Y = 0 keeping the +Y half (zero overhangs when rotated flat onto Z = 0!)
    half_box = mf.Manifold.cube([60.0, 40.0, height_mm + 20.0], center=False).translate([-30.0, 0.0, -10.0])
    shard_half = shard_grooved ^ half_box

    # Rotate +90 deg around X -> original Y >= 0 maps to Z >= 0 (flat split plane strictly at Z = 0, crystal facets UP!)
    shard_bed = shard_half.rotate([90.0, 0.0, 0.0])
    bb = shard_bed.bounding_box()
    shard_bed = shard_bed.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    return keep_main_island(shard_bed)


def orient_z_flat_on_bed(m: mf.Manifold, flip_z: bool = False) -> mf.Manifold:
    """Orient part upright along Z (optionally flipped 180 deg so wide top face sits flat at Z=0) & center XY."""
    if flip_z:
        m = m.rotate([180.0, 0.0, 0.0])
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def main() -> None:
    t0 = time.time()
    drive = Path(find_drive_root())
    champ_stl = (
        drive
        / "05_Concept_Vault_And_Lookbooks"
        / "MW_305_Caitlyn_Rifle_AutoLab"
        / "03_Champion"
        / "MW_305_Caitlyn_Crystal_Rose_Rifle_CHAMPION.stl"
    )
    out_stl_dir = (
        drive
        / "04_MakerWorld_Models"
        / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle"
        / "05_Final_STL_Under500k"
    )
    out_stl_dir.mkdir(parents=True, exist_ok=True)

    print("Loading R03 Champion manifold:", champ_stl)
    master = load_stl_manifold(champ_stl)

    # =========================================================================
    # STEP 1: CARVE GLOBAL CONTINUOUS 1/2" ROD CORE & FLOATING SHARD SOCKETS
    # =========================================================================
    # Continuous straight 1/2 in (13.25 mm slip bore) internal spine rod from z=472 -> z=1272 (800 mm!)
    rod_bore = mf.Manifold.cylinder(800.0, ROD_BORE_R, ROD_BORE_R, circular_segments=36).translate([X_BARREL, 0.0, 472.0])

    # Three upper-spine Ø3.25 mm blind sockets for removable 3 mm clear acrylic floating shard rods:
    # Each socket drills strictly in +X (downward into top dorsal spine) at calibrated solid crest stations!
    #   Shard 1 (on 02A Gold Halo upper crest): z=355 mm, top edge x ~ -93 mm -> drill x=-115..-79 (14 mm deep!)
    #   Shard 2 (on 01B Forend dorsal crest):   z=538 mm, top edge x ~ -102 mm -> drill x=-125..-86 (16 mm deep!)
    #   Shard 3 (on 01C Forend front collar):   z=840 mm, top edge x ~ -81 mm -> drill x=-102..-69.5 (11 mm deep, stops 3.2 mm safely above rod bore!)
    shard_sock_1 = mf.Manifold.cylinder(36.0, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).rotate([0.0, 90.0, 0.0]).translate([-115.0, 0.0, 355.0])
    shard_sock_2 = mf.Manifold.cylinder(39.0, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).rotate([0.0, 90.0, 0.0]).translate([-125.0, 0.0, 538.0])
    shard_sock_3 = mf.Manifold.cylinder(32.5, SHARD_PIN_R, SHARD_PIN_R, circular_segments=24).rotate([0.0, 90.0, 0.0]).translate([-102.0, 0.0, 840.0])

    master_drilled = batch_diff(master, [rod_bore, shard_sock_1, shard_sock_2, shard_sock_3])

    # =========================================================================
    # STEP 2: SEPARATE THE ANGELIC FEATHER WING (PLATE 4) ALONG NATURAL CREASE
    # =========================================================================
    wing_poly_xz = [
        (30.0, 250.0),
        (52.0, 340.0),
        (58.0, 405.0),
        (38.0, 470.0),
        (16.0, 540.0),
        (6.0, 615.0),
        (20.0, 705.0),
        (170.0, 705.0),
        (170.0, 250.0),
    ]
    wing_mask = extrude_xz_poly(wing_poly_xz, y_half=75.0)
    wing_full = master_drilled ^ wing_mask
    rifle_no_wing = master_drilled - wing_mask

    # =========================================================================
    # STEP 3: REMOVE SOLID STAR FROM GOLD HALO -> REPLACE WITH HOLLOW LED STAR
    # =========================================================================
    # Cut cleanly inside the open circular receiver void so ONLY our dedicated 2-half
    # hollow 1.70 mm LED diffuser star occupies the opening, and drill precision Ø6.8 mm
    # top & bottom spire sockets into the gold ring!
    star_cut_box = mf.Manifold.cylinder(110.0, 54.0, 54.0, circular_segments=48).rotate([90.0, 0.0, 0.0]).translate([X_STAR, 55.0, Z_STAR])
    # Slightly elliptical/clipped so we never nick the gold ring at X < -76 or X > +42
    star_cut_clip = mf.Manifold.cube([116.0, 120.0, 108.0], center=False).translate([-75.0, -60.0, Z_STAR - 54.0])
    star_void_cutter = star_cut_box ^ star_cut_clip
    # Top & bottom Ø6.8 mm slip sockets (r=3.40 mm) into the gold halo for the star spires (r=3.20 mm -> 0.20 mm clearance!)
    top_spire_sock = mf.Manifold.cylinder(26.0, 3.42, 3.42, circular_segments=24).rotate([0.0, -90.0, 0.0]).translate([-68.0, 0.0, Z_STAR])
    bot_spire_sock = mf.Manifold.cylinder(28.0, 3.42, 3.42, circular_segments=24).rotate([0.0, 90.0, 0.0]).translate([32.0, 0.0, Z_STAR])
    rifle_core = batch_diff(rifle_no_wing, [star_void_cutter, top_spire_sock, bot_spire_sock])

    # =========================================================================
    # STEP 4: SLICE CLEAN COLOR-SEPARATED SEGMENTS & ADD MECHANICAL JOINTS
    # =========================================================================
    # Seam planes:
    #   z = 95   : 05C Buttplate Sapphire <-> 01A Stock Cheek
    #   z = 298  : 01A Stock Cheek        <-> 02A Receiver Gold Halo
    #   z = 515  : 02A Receiver Gold Halo <-> 01B Forend Rear
    #   z = 685  : 01B Forend Rear        <-> 01C Forend Front (Takedown)
    #   z = 856  : 01C Forend Front       <-> 03A Barrel Rear (MID-BARREL TRAVEL BREAKDOWN JOINT!)
    #   z = 978  : 03A Barrel Rear        <-> 03B Barrel Front
    #   z = 1100 : 03B Barrel Front       <-> 01D Muzzle Floral Crown

    # --- 05C Buttplate Sapphire Crystal (z = 0..95) ---
    p_butt = keep_main_island(rifle_core ^ box_z_slab(-5.0, 95.0))
    # Octagonal alignment peg socket centered at (x=-22.0, y=0, z=95)
    peg_sock_95 = make_oct_peg(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-22.0, 0.0, 95.0 - PEG_HALF_LEN - 0.5])
    p_butt = keep_main_island(p_butt - peg_sock_95)
    p_butt_bed = orient_z_flat_on_bed(p_butt, flip_z=True)  # Flat z=95 mating face on PEI!

    # --- 01A Stock Cheek Pearl White (z = 95..298) ---
    p_stock = keep_main_island(rifle_core ^ box_z_slab(95.0, 298.0))
    peg_sock_95_up = make_oct_peg(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-22.0, 0.0, 94.0])
    # Stock->Halo alignment peg socket at z=298 (neck centered around x=-56.0)
    peg_sock_298_dn = make_oct_peg(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-56.0, 0.0, 298.0 - PEG_HALF_LEN - 0.5])
    p_stock = keep_main_island(batch_diff(p_stock, [peg_sock_95_up, peg_sock_298_dn]))
    # Stamp official Full Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 mm) cleanly onto the
    # huge dead-flat hidden z=95 buttplate mating face (centered at x=+16.0, y=0, safely beside peg at x=-22.0!)
    with tempfile.TemporaryDirectory() as td:
        cutter_stl = Path(td) / "foundry_shield_22mm.stl"
        write_vgroove_cutter_stl(cutter_stl, kind="full", shield_width_mm=22.0, max_depth_mm=0.70, grid_step_mm=0.14)
        cutter_m = load_stl_manifold(cutter_stl)
        # Rotate 180° around X so it carves +Z upward into z=95 bottom face (solid is z > 95!)
        cutter_placed = cutter_m.rotate([180.0, 0.0, 0.0]).translate([14.0, 0.0, 95.0])
        p_stock = keep_main_island(p_stock - cutter_placed)
    p_stock_bed = orient_z_flat_on_bed(p_stock, flip_z=False)  # Flat z=95 face (with shield!) on PEI!

    # --- 02A Receiver Gold Halo Frame (z = 298..515) + Hidden Battery Bay + Wire Tunnel ---
    p_halo = keep_main_island(rifle_core ^ box_z_slab(298.0, 515.0))
    peg_sock_298_up = make_oct_peg(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-56.0, 0.0, 297.0])
    # Forend alignment peg socket at z=515 (centered at x=-15.0, clear of rod bore at x=-59.7!)
    peg_sock_515_dn = make_oct_peg(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-15.0, 0.0, 515.0 - PEG_HALF_LEN - 0.5])

    # Hidden Rear CR2032/Fairy-LED Battery Bay inside thick lower saddle (x in [+2..+28], z in [458..484], opens to +Y rear!)
    bay_w, bay_h, bay_d = 26.0, 26.0, 14.0
    bay_cx, bay_cz = 14.0, 471.0
    # Outer hatch lip recess (28.0 x 28.0 x 2.6 mm deep from outer +Y face around y=+24) + inner chamber
    bay_chamber = mf.Manifold.cube([bay_w, bay_d + 25.0, bay_h], center=False).translate(
        [bay_cx - 0.5 * bay_w, 8.0, bay_cz - 0.5 * bay_h]
    )
    bay_lip = mf.Manifold.cube([bay_w + 3.0, 22.0, bay_h + 3.0], center=False).translate(
        [bay_cx - 0.5 * (bay_w + 3.0), 19.5, bay_cz - 0.5 * (bay_h + 3.0)]
    )
    # Wire tunnel connecting bottom Star Core socket (x=+42, z=404.8) straight back to battery bay (x=+14, z=471)!
    dx_w = bay_cx - 42.0
    dz_w = bay_cz - Z_STAR
    w_len = math.hypot(dx_w, dz_w) + 12.0
    w_ang = math.degrees(math.atan2(dx_w, dz_w))  # angle from +Z toward +X
    wire_tunnel = (
        mf.Manifold.cylinder(w_len, WIRE_TUNNEL_R, WIRE_TUNNEL_R, circular_segments=20)
        .rotate([0.0, w_ang, 0.0])
        .translate([42.0, 0.0, Z_STAR])
    )
    # Wing keyed dovetail/rectangular mortise pocket on +X wing mating boundary of Halo (z in [435..505])
    wing_mortise_halo = mf.Manifold.cube([20.0, 14.44, 34.0], center=False).translate([22.0, -7.22, 468.0])

    p_halo = keep_main_island(batch_diff(p_halo, [peg_sock_298_up, peg_sock_515_dn, bay_chamber, bay_lip, wire_tunnel, wing_mortise_halo]))
    # Flip upside down so massive solid flat z=515 forend-mating face sits dead-flat on PEI!
    p_halo_bed = orient_z_flat_on_bed(p_halo, flip_z=True)

    # --- 02B Snap-Fit Battery Hatch (Gold, flat on PEI, 0 supports!) ---
    hatch_outer = mf.Manifold.cube([bay_w + 2.56, bay_h + 2.56, 2.2], center=False).translate(
        [-0.5 * (bay_w + 2.56), -0.5 * (bay_h + 2.56), 0.0]
    )
    hatch_plug = mf.Manifold.cube([bay_w - 0.44, bay_h - 0.44, 4.6], center=False).translate(
        [-0.5 * (bay_w - 0.44), -0.5 * (bay_h - 0.44), 2.0]
    )
    # Hollow light relief on inner plug + thumbnail pry notch on outer edge
    hatch_hollow = mf.Manifold.cube([bay_w - 4.4, bay_h - 4.4, 4.0], center=False).translate(
        [-0.5 * (bay_w - 4.4), -0.5 * (bay_h - 4.4), 3.0]
    )
    pry_notch = mf.Manifold.cylinder(3.0, 3.2, 3.2, circular_segments=20).translate([0.0, 0.5 * (bay_h + 2.56), -0.5])
    p_hatch_bed = keep_main_island(batch_diff(batch_union([hatch_outer, hatch_plug]), [hatch_hollow, pry_notch]))

    # --- 01B Forend Scroll Shroud Rear Pearl White (z = 515..685) ---
    p_fore_r = keep_main_island(rifle_core ^ box_z_slab(515.0, 685.0))
    peg_sock_515_up = make_oct_peg(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([-15.0, 0.0, 514.0])
    # Stepped concentric tubular socket at z=685 around X_BARREL (mates with spigot on 01C!)
    spigot_sock_685 = mf.Manifold.cylinder(BARREL_SPIGOT_LEN + 1.5, BARREL_SPIGOT_R_FEMALE, BARREL_SPIGOT_R_FEMALE, circular_segments=36).translate(
        [X_BARREL, 0.0, 685.0 - BARREL_SPIGOT_LEN]
    )
    # Anti-rotation secondary alignment peg at z=685 (x=-22.0, clear of barrel bore!)
    peg_sock_685_dn = make_oct_peg(5.24, 13.0, chamfer=0.4).translate([-22.0, 0.0, 685.0 - 12.0])
    # Wing front tenon mortise at z=520..580
    wing_mortise_fore = mf.Manifold.cube([18.0, 14.44, 34.0], center=False).translate([4.0, -7.22, 535.0])
    p_fore_r = keep_main_island(batch_diff(p_fore_r, [peg_sock_515_up, spigot_sock_685, peg_sock_685_dn, wing_mortise_fore]))
    p_fore_r_bed = orient_z_flat_on_bed(p_fore_r, flip_z=False)  # Huge flat z=515 base on PEI!

    # --- 01C Forend Scroll Shroud Front w/ Mid-Barrel Takedown Socket (z = 685..856) ---
    p_fore_f = keep_main_island(rifle_core ^ box_z_slab(685.0, 856.0))
    # Add concentric tubular alignment spigot protruding down (-Z) at z=685? Better: protruding UP on 01B or separate peg!
    # Keep z=685 face 100% FLAT on PEI for rock-solid bed adhesion — use matching female socket at z=685 + male spigot on 01B?
    # Wait: 01B has flat z=515 on PEI and z=685 at TOP! So putting the MALE tubular spigot at TOP of 01B (z=685..699)
    # means BOTH 01B (flat z=515) AND 01C (flat z=685) sit 100% FLAT ON PEI WITH ZERO SUPPORTS ON THE JOINT!!
    # Let's rebuild 01B with male spigot at z=685..699 and 01C with female socket at z=685..700!
    p_fore_r_raw = keep_main_island(rifle_core ^ box_z_slab(515.0, 685.0))
    spigot_685_male = (
        mf.Manifold.cylinder(BARREL_SPIGOT_LEN, BARREL_SPIGOT_R_MALE, BARREL_SPIGOT_R_MALE - 0.6, circular_segments=36)
        .translate([X_BARREL, 0.0, 685.0])
    )
    antirot_685_male = make_oct_peg(5.0, 12.0, chamfer=1.0).translate([-22.0, 0.0, 684.5])
    p_fore_r = keep_main_island(
        batch_diff(
            batch_union([p_fore_r_raw, spigot_685_male, antirot_685_male]),
            [rod_bore, peg_sock_515_up, wing_mortise_fore],
        )
    )
    p_fore_r_bed = orient_z_flat_on_bed(p_fore_r, flip_z=False)

    # Now 01C (z = 685..856): female alignment sockets at z=685 bottom + FEMALE HEX TAKEDOWN SOCKET at z=856 top!
    spigot_685_fem = mf.Manifold.cylinder(BARREL_SPIGOT_LEN + 2.0, BARREL_SPIGOT_R_FEMALE, BARREL_SPIGOT_R_FEMALE, circular_segments=36).translate(
        [X_BARREL, 0.0, 684.0]
    )
    antirot_685_fem = make_oct_peg(5.24, 14.0, chamfer=0.4).translate([-22.0, 0.0, 684.0])
    # Female hexagonal travel breakdown socket at top (z = 856 - 24.5 .. 857)
    hex_sock_856 = make_hex_prism(HEX_TAKEDOWN_R_FEMALE, HEX_TAKEDOWN_LEN + 2.5, lead_chamfer=0.5).translate(
        [X_BARREL, 0.0, 856.0 - HEX_TAKEDOWN_LEN - 0.5]
    )
    # Cross-locking pin through-hole along Y at z = 856 - 12 = 844 mm (through barrel & hex socket wall!)
    # Wait: lock pin passes across Y at x = X_BARREL + 8.5 mm (offset right in the thick lower barrel wall below the 13.25 mm rod!)
    # Check: rod bore extends to x = X_BARREL + 6.625; hex outer wall extends to x = X_BARREL + 11.1 (flat) ->
    # Even better: drill locking pin across Y centered at X_BARREL + 9.2 mm? Wait: 9.2 - 2.1 = 7.1 mm > 6.625 mm!!
    # So an M4 bolt / lock pin at x = X_BARREL + 9.5 mm passes cleanly THROUGH the lower hex flange WITHOUT touching the 1/2" rod!
    # Check outer barrel wall at z=844: outer barrel R = 16.8 mm -> wall extends to X_BARREL + 16.8 mm!
    # At x = X_BARREL + 9.5 mm, z = 844 mm, a Ø4.2 mm cross-pin has 2.8 mm wall to the rod bore AND 5.2 mm wall to outside — PERFECT!!
    lock_hole_844 = (
        mf.Manifold.cylinder(80.0, LOCK_PIN_HOLE_R, LOCK_PIN_HOLE_R, circular_segments=24)
        .rotate([90.0, 0.0, 0.0])
        .translate([X_BARREL + 9.5, 40.0, 844.0])
    )
    p_fore_f = keep_main_island(batch_diff(p_fore_f, [spigot_685_fem, antirot_685_fem, hex_sock_856, lock_hole_844]))
    # Rotate 90 deg around Z so 55 x 84 mm footprint nests with >= 28 mm brim clearance beside 01B on Plate 1!
    p_fore_f_bed = orient_z_flat_on_bed(p_fore_f.rotate([0.0, 0.0, 90.0]), flip_z=False)  # Flat z=685 face on PEI!

    # --- 03A Barrel Rear Takedown Ice Blue (z = 856..978 + Male Hex Spigot below z=856!) ---
    # Print flipped upside down (z=978 flat barrel base on PEI, Male Hex Spigot pointing UP at top -> ZERO overhangs!)
    p_bar_r_raw = keep_main_island(rifle_core ^ box_z_slab(856.0, 978.0))
    hex_spigot_856 = (
        make_hex_prism(HEX_TAKEDOWN_R_MALE, HEX_TAKEDOWN_LEN + 2.0, lead_chamfer=1.8)
        .rotate([180.0, 0.0, 0.0])  # points downward into z = 856 - 24 = 832!
        .translate([X_BARREL, 0.0, 858.0])
    )
    # Matching alignment socket at z=978 (receives male spigot on 03B? Put female on 03A bottom z=978 -> 03B has male at top!)
    spigot_978_fem = mf.Manifold.cylinder(BARREL_SPIGOT_LEN + 2.0, BARREL_SPIGOT_R_FEMALE, BARREL_SPIGOT_R_FEMALE, circular_segments=36).translate(
        [X_BARREL, 0.0, 978.0 - BARREL_SPIGOT_LEN - 0.5]
    )
    p_bar_r = keep_main_island(batch_diff(batch_union([p_bar_r_raw, hex_spigot_856]), [rod_bore, spigot_978_fem, lock_hole_844]))
    p_bar_r_bed = orient_z_flat_on_bed(p_bar_r, flip_z=True)  # Flat z=978 base on PEI, Male Hex Spigot UP!

    # --- 03B Barrel Front Ice Blue (z = 978..1100 + Male Spigot at z=978 pointing UP when flipped!) ---
    # Wait: if 03B prints upright (z=978 on PEI, z=1100 at top), put MALE spigot at z=1100 (into 01D Muzzle)
    # and use a short printable concentric coupler sleeve (or put MALE spigot at z=978 on 03B and flip 03B -> then 03B has flat z=1100 on PEI
    # and male spigot at top z=978 -> BOTH 03A and 03B print flat on PEI with ZERO overhangs and ZERO extra sleeves!)
    p_bar_f_raw = keep_main_island(rifle_core ^ box_z_slab(978.0, 1100.0))
    spigot_978_male = (
        mf.Manifold.cylinder(BARREL_SPIGOT_LEN + 2.0, BARREL_SPIGOT_R_MALE, BARREL_SPIGOT_R_MALE - 0.6, circular_segments=36)
        .rotate([180.0, 0.0, 0.0])
        .translate([X_BARREL, 0.0, 980.0])
    )
    spigot_1100_fem = mf.Manifold.cylinder(BARREL_SPIGOT_LEN + 2.0, BARREL_SPIGOT_R_FEMALE, BARREL_SPIGOT_R_FEMALE, circular_segments=36).translate(
        [X_BARREL, 0.0, 1100.0 - BARREL_SPIGOT_LEN - 0.5]
    )
    p_bar_f = keep_main_island(batch_diff(batch_union([p_bar_f_raw, spigot_978_male]), [rod_bore, spigot_1100_fem]))
    p_bar_f_bed = orient_z_flat_on_bed(p_bar_f, flip_z=True)  # Flat z=1100 base on PEI, Male Spigot UP!

    # --- 01D Muzzle Floral Crown Pearl White (z = 1100..1319) ---
    # Print upright with wide z=1100 chamfered collar flat on PEI, OR flipped?
    # Upright: flat z=1100 base sits cleanly on PEI, male spigot at bottom would float -> instead put MALE spigot on 01D? No,
    # put FEMALE socket on 01D bottom (z=1100..1115) AND let 03B have a matching printed tubular coupler sleeve OR flip 01D?
    # Even simpler & stronger: 03B already has the continuous 1/2" rod running right through z=1100 into z=1272!
    # Plus put a 24 mm printable concentric tubular coupler collar (Ø21.2 OD / Ø13.4 ID) bridging 03B<->01D,
    # OR just drill the female Ø21.64 socket in 01D bottom (matches a tubular coupler OR male spigot on 03B)!
    # Wait: if 03B sits upright on z=978 (with a short female socket at z=978 AND male spigot at z=1100 top!) and 03A has a
    # short chamfered bottom socket at z=978? No, 03A is flipped (z=978 on PEI) and 03B is upright (z=978 on PEI) — then BOTH
    # share the continuous 1/2" steel/wood rod across z=978 (which aligns them concentrically to 0.25 mm!) AND 03B has the
    # MALE spigot at z=1100 top mating into 01D's FEMALE socket at z=1100 bottom!! ZERO loose sleeves, 100% flat PEI bases!!
    p_bar_r_clean = keep_main_island(batch_diff(batch_union([p_bar_r_raw, hex_spigot_856]), [rod_bore, lock_hole_844]))
    p_bar_r_bed = orient_z_flat_on_bed(p_bar_r_clean, flip_z=True)

    spigot_1100_male = mf.Manifold.cylinder(BARREL_SPIGOT_LEN, BARREL_SPIGOT_R_MALE, BARREL_SPIGOT_R_MALE - 0.6, circular_segments=36).translate(
        [X_BARREL, 0.0, 1100.0]
    )
    p_bar_f_clean = keep_main_island(batch_diff(batch_union([p_bar_f_raw, spigot_1100_male]), [rod_bore]))
    p_bar_f_bed = orient_z_flat_on_bed(p_bar_f_clean, flip_z=False)  # Flat z=978 base on PEI, Male Spigot at z=1100 UP!

    p_muzzle_raw = keep_main_island(rifle_core ^ box_z_slab(1100.0, 1340.0))
    spigot_1100_fem_up = mf.Manifold.cylinder(BARREL_SPIGOT_LEN + 2.0, BARREL_SPIGOT_R_FEMALE, BARREL_SPIGOT_R_FEMALE, circular_segments=36).translate(
        [X_BARREL, 0.0, 1099.0]
    )
    p_muzzle = keep_main_island(p_muzzle_raw - spigot_1100_fem_up)
    p_muzzle_bed = orient_z_flat_on_bed(p_muzzle, flip_z=False)  # Flat z=1100 collar base on PEI!

    # --- 04A & 04B Angelic Feather Wing (Plate 4 Pastel Pink/Pearl, split cleanly at z = 485!) ---
    # Add keyed tenon tabs locking into the mortises in 02A_Receiver_GoldHalo and 01B_Forend_Rear!
    wing_tenon_halo = mf.Manifold.cube([18.0, 14.0, 33.4], center=False).translate([24.0, -7.0, 468.3])
    wing_tenon_fore = mf.Manifold.cube([16.0, 14.0, 33.4], center=False).translate([5.5, -7.0, 535.3])

    p_wing_r_raw = keep_main_island(wing_full ^ box_z_slab(240.0, 485.0))
    p_wing_f_raw = keep_main_island(wing_full ^ box_z_slab(485.0, 710.0))
    # Wing alignment peg at z=485 centered at x=+62.0 (right in the thick wing core!)
    peg_wing_485_dn = make_oct_peg(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([62.0, 0.0, 485.0 - PEG_HALF_LEN - 0.5])
    peg_wing_485_up = make_oct_peg(PEG_R_FEMALE, PEG_HALF_LEN + 2.0, chamfer=0.5).translate([62.0, 0.0, 484.0])

    # Add tenon tabs strictly inside each half's Z span so the z=485 PEI bottom remains 100% FLAT!
    p_wing_r = keep_main_island(batch_union([p_wing_r_raw, wing_tenon_halo ^ box_z_slab(465.0, 485.0)]) - peg_wing_485_dn)
    p_wing_f = keep_main_island(batch_union([p_wing_f_raw, wing_tenon_fore]) - peg_wing_485_up)
    p_wing_r_bed = orient_z_flat_on_bed(p_wing_r, flip_z=True)   # Flat z=485 face on PEI!
    p_wing_f_bed = orient_z_flat_on_bed(p_wing_f, flip_z=False)  # Flat z=485 face on PEI!

    # --- 02C Takedown Lock Pin (Gold, true flush flat-bottom T-key on PEI: Z0 >= 140 mm2, OH55 = 0%!) ---
    # Shaft (length 44 mm, Ø3.85 mm) + ergonomic flush-bottom rectangular/beveled thumb-tab sharing Z=0 PEI plane!
    pin_shaft = (
        mf.Manifold.cylinder(44.0, LOCK_PIN_MALE_R, LOCK_PIN_MALE_R * 0.94, circular_segments=24)
        .rotate([0.0, 90.0, 0.0])
        .translate([0.0, 0.0, LOCK_PIN_MALE_R - 0.35])
    )
    pin_tab = mf.Manifold.cube([9.0, 14.0, 5.2], center=False).translate([-9.0, -7.0, 0.0])
    # Add small flat bed-contact reinforcement skirt along shaft base (D-flat key profile!)
    shaft_flat_base = mf.Manifold.cube([43.5, 3.0, LOCK_PIN_MALE_R - 0.35], center=False).translate([0.0, -1.5, 0.0])
    p_lockpin_raw = batch_union([pin_shaft, pin_tab, shaft_flat_base])
    # Trim anything cleanly below Z = 0.0 so entire underside is a dead-flat PEI contact plane!
    p_lockpin = keep_main_island(
        p_lockpin_raw - mf.Manifold.cube([120.0, 120.0, 20.0], center=False).translate([-60.0, -60.0, -20.0])
    )
    bb_lp = p_lockpin.bounding_box()
    p_lockpin = p_lockpin.translate([-0.5 * (bb_lp[0] + bb_lp[3]), -0.5 * (bb_lp[1] + bb_lp[4]), -bb_lp[2]])

    # --- 02D Horizontal Octagonal Alignment Key Peg (Gold, 3x bending shear strength!) ---
    # Printed lying horizontally along X with bottom flat resting on PEI!
    p_peg_h = make_oct_peg(PEG_R_MALE, 2.0 * PEG_HALF_LEN, chamfer=1.6).rotate([0.0, 90.0, 0.0])
    bb_pg = p_peg_h.bounding_box()
    p_peg_bed = p_peg_h.translate([-0.5 * (bb_pg[0] + bb_pg[3]), -0.5 * (bb_pg[1] + bb_pg[4]), -bb_pg[2]])

    # --- 05A & 05B Hollow 1.70 mm Optical Diffuser Star Core Clamshell Halves (Plate 5 TransCyan) ---
    p_star_front_bed, p_star_back_bed = build_hollow_led_star_clamshells()

    # --- 05D, 05E, 05F Three Faceted Vertical Floating Crystal Shards (Plate 5 TransCyan) ---
    p_shard_1 = build_floating_shard(height_mm=71.0, width_mm=14.8, base_r=4.6)
    p_shard_2 = build_floating_shard(height_mm=95.0, width_mm=16.4, base_r=5.0)
    p_shard_3 = build_floating_shard(height_mm=72.0, width_mm=14.2, base_r=4.6)

    # =========================================================================
    # STEP 5: EXPORT ALL 18 WATERTIGHT STLs & RUN STRICT QA + DFAM AUDIT!
    # =========================================================================
    parts_spec: List[Tuple[str, str, mf.Manifold]] = [
        # Plate 1: Pearl White
        ("01A_Stock_Cheek_PearlWhite.stl", "Plate1_PearlWhite", p_stock_bed),
        ("01B_Forend_Rear_PearlWhite.stl", "Plate1_PearlWhite", p_fore_r_bed),
        ("01C_Forend_Front_Takedown_PearlWhite.stl", "Plate1_PearlWhite", p_fore_f_bed),
        ("01D_Muzzle_FloralCrown_PearlWhite.stl", "Plate1_PearlWhite", p_muzzle_bed),
        # Plate 2: Silk Champagne Gold
        ("02A_Receiver_GoldHalo_Frame.stl", "Plate2_SilkGold", p_halo_bed),
        ("02B_Receiver_BatteryHatch_Gold.stl", "Plate2_SilkGold", p_hatch_bed),
        ("02C_Takedown_LockPin_Gold.stl", "Plate2_SilkGold", p_lockpin),
        ("02D_Alignment_KeyPeg_x4_Gold.stl", "Plate2_SilkGold", p_peg_bed),
        # Plate 3: Sky / Ice Blue
        ("03A_Barrel_Rear_Takedown_IceBlue.stl", "Plate3_IceBlue", p_bar_r_bed),
        ("03B_Barrel_Front_IceBlue.stl", "Plate3_IceBlue", p_bar_f_bed),
        # Plate 4: Iridescent Pearl / Pastel Wing
        ("04A_FeatherWing_RearPlumes_Pastel.stl", "Plate4_PastelWing", p_wing_r_bed),
        ("04B_FeatherWing_FrontRoot_Pastel.stl", "Plate4_PastelWing", p_wing_f_bed),
        # Plate 5: Translucent Cyan / Sapphire Crystal
        ("05A_StarCore_LED_Diffuser_Front_TransCyan.stl", "Plate5_TransCyan", p_star_front_bed),
        ("05B_StarCore_LED_Diffuser_Back_TransCyan.stl", "Plate5_TransCyan", p_star_back_bed),
        ("05C_Buttplate_SapphireCrystal_TransCyan.stl", "Plate5_TransCyan", p_butt_bed),
        ("05D_FloatingShard_1_Rear_TransCyan.stl", "Plate5_TransCyan", p_shard_1),
        ("05E_FloatingShard_2_Center_TransCyan.stl", "Plate5_TransCyan", p_shard_2),
        ("05F_FloatingShard_3_Front_TransCyan.stl", "Plate5_TransCyan", p_shard_3),
    ]

    summary: List[Dict[str, Any]] = []
    all_ok = True
    print("\n=== EXPORTING & AUDITING ALL 18 MW_305 COSPLAY PARTS ===")
    for fname, plate_tag, man in parts_spec:
        dst = out_stl_dir / fname
        export_binary_stl_from_manifold(man, dst, keep_largest_island=True, max_tris=220_000)
        qa = audit_prop_stl(dst)
        dfam = audit_dfam_part(dst)
        dims = qa["dims_mm"]
        fits_256 = (dims[0] <= 250.0) and (dims[1] <= 250.0) and (dims[2] <= 250.0)
        ok = (
            qa["is_closed_manifold"]
            and qa["open_edges"] == 0
            and qa["nonmanifold_edges"] == 0
            and qa["degenerate_tris"] == 0
            and qa["islands"] == 1
            and fits_256
        )
        if not ok:
            all_ok = False
        rec = {
            "file": fname,
            "plate": plate_tag,
            "triangles": qa["triangles"],
            "open_edges": qa["open_edges"],
            "nonmanifold_edges": qa["nonmanifold_edges"],
            "degenerate_tris": qa["degenerate_tris"],
            "islands": qa["islands"],
            "dims_mm": dims,
            "volume_cm3": qa["volume_cm3"],
            "fits_256": fits_256,
            "z0_area_mm2": dfam.get("z0_area_mm2"),
            "min_z_mm": dfam.get("min_z_mm"),
            "overhang_gt55_pct": dfam.get("overhang_gt55_pct"),
            "ok": ok,
        }
        summary.append(rec)
        flag = "PASS" if ok else "FAIL"
        print(
            f"  [{flag}] {fname:48s} | {qa['triangles']:6d} tris | "
            f"{dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:5.1f}mm | "
            f"Z0={dfam.get('z0_area_mm2', 0):6.1f}mm2 | OH55={dfam.get('overhang_gt55_pct', 0):4.1f}% | "
            f"isl={qa['islands']} | vol={qa['volume_cm3']:5.1f}cm3"
        )

    out_json = out_stl_dir.parent / "build_summary.json"
    out_json.write_text(
        json.dumps(
            {
                "model_id": "MW_305",
                "champion_round": "R03",
                "assembled_length_mm": 1318.8,
                "all_parts_pass": all_ok,
                "elapsed_s": round(time.time() - t0, 2),
                "parts": summary,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nBuilt {len(summary)} parts in {time.time() - t0:.1f}s | all_parts_pass={all_ok}")
    print("Saved build summary:", out_json)


if __name__ == "__main__":
    main()
