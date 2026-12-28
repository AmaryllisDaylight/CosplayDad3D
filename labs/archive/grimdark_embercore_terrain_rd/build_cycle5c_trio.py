#!/usr/bin/env python3
"""
Cycle 5C Builder — EmberCore Synchronized Illuminated Grimdark Terrain (Phase 1 Proof Trio)
===========================================================================================
Builds 4 complete, print-ready, support-free, 100% parametric CAD kits (MakerWorld Exclusive safe!):
  - EC00 : Universal EmberCore Dual-Compatible Pod & Light-Pipe Tool Kit (4 STLs + .3mf)
  - EC01 : Battle-Scarred Orbital Landing Pad (6"x6" / 152.4x152.4x30mm) (5 STLs + .3mf)
  - EC02 : Twin Plasma Reactor Conduit (6"x6" / 152.4x152.4x132mm) (5 STLs + .3mf)
  - EC03 : Ruined Sanctuary Altar & Rose-Window Arch (6"x4" / 152.4x101.6x148mm) (5 STLs + .3mf)

Also writes assembled world-space scene JSON + cutaway STL + glowing filament pipe preview STLs
so `render_cycle5c_showcase.py` renders exact Cycles emissive hero & optical-cutaway boards!

All heavy binaries go strictly to Google Drive:
  G:\\My Drive\\!cosplaydad3d\\Grim Dark\\14_Cycle5_EmberCore_LED_Terrain\\
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import manifold3d as mf
import numpy as np

# Ensure repo root & local lab dir on path
LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
for p in (str(REPO_ROOT), str(LAB_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from cosplaydad.cad import pack_3mf
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    build_openlock_port_cutter,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
)
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_watertight_stl
from cosplaydad.cad.terrain_audit import audit_terrain_ip_metadata
from cosplaydad.config import find_drive_root

import embercore_pod as ep

OUT_ROOT = find_drive_root() / "Grim Dark" / "14_Cycle5_EmberCore_LED_Terrain"


# ==============================================================================
# SMALL GEOMETRY HELPERS
# ==============================================================================
def _chevron_poly_2d(cx: float, cy: float, width: float, depth: float, thick: float, dir_y: float = 1.0) -> List[Tuple[float, float]]:
    """Pointed V-chevron runway arrow centered at (cx, cy), pointing along dir_y (+1 or -1)."""
    hw = width * 0.5
    tip = cy + dir_y * (depth * 0.5)
    tail = cy - dir_y * (depth * 0.5)
    pts = [
        (cx, tip),
        (cx + hw, tail),
        (cx + hw, tail + dir_y * thick),
        (cx, tip - dir_y * thick * 1.15),
        (cx - hw, tail + dir_y * thick),
        (cx - hw, tail),
    ]
    return ensure_ccw(pts)


def _oct_prism(radius_flat: float, z0: float, z1: float, rot_deg: float = 22.5) -> mf.Manifold:
    h = max(0.05, float(z1) - float(z0))
    return mf.Manifold.cylinder(h, radius_flat, radius_flat, 8).rotate([0.0, 0.0, rot_deg]).translate([0.0, 0.0, float(z0)])


def _oct_frustum(r0: float, r1: float, z0: float, z1: float, rot_deg: float = 22.5) -> mf.Manifold:
    h = max(0.05, float(z1) - float(z0))
    return mf.Manifold.cylinder(h, r0, r1, 8).rotate([0.0, 0.0, rot_deg]).translate([0.0, 0.0, float(z0)])


def _cyl_z(r: float, z0: float, z1: float, segs: int = 32) -> mf.Manifold:
    h = max(0.05, float(z1) - float(z0))
    return mf.Manifold.cylinder(h, r, r, segs).translate([0.0, 0.0, float(z0)])


def _openlock_edges_4(half_x: float, half_y: float) -> List[mf.Manifold]:
    """Standard OpenLOCK v5.5 clip slots centered on all 4 cardinal edges (peaked <=41 deg roof!)."""
    cuts: List[mf.Manifold] = []
    # ±Y edges
    for sy in (-1.0, 1.0):
        for ox in (-38.0, 38.0):
            c = build_openlock_port_cutter(depth_mm=10.5, height_mm=7.4, peaked_roof=True)
            if sy > 0:
                c = c.rotate([0.0, 0.0, 180.0])
            cuts.append(c.translate([ox, sy * (half_y + 0.2), 0.0]))
    # ±X edges
    for sx in (-1.0, 1.0):
        for oy in (-38.0, 38.0):
            c = build_openlock_port_cutter(depth_mm=10.5, height_mm=7.4, peaked_roof=True)
            c = c.rotate([0.0, 0.0, 90.0 if sx > 0 else -90.0])
            cuts.append(c.translate([sx * (half_x + 0.2), oy, 0.0]))
    return cuts


def _pointed_lancet_2d(cx: float, hw: float, z0: float, z_spring: float, z_apex: float, n_arc: int = 10) -> List[Tuple[float, float]]:
    """True two-centered Gothic pointed lancet arch (`<= 45 deg` self-supporting crown!)."""
    pts: List[Tuple[float, float]] = [(cx - hw, z0), (cx + hw, z0), (cx + hw, z_spring)]
    for i in range(1, n_arc + 1):
        t = i / float(n_arc)
        ang = t * (math.pi * 0.5)
        px = cx + hw * math.cos(ang)
        pz = z_spring + (z_apex - z_spring) * math.sin(ang) ** 0.85
        pts.append((px, pz))
    for i in range(n_arc - 1, -1, -1):
        t = i / float(n_arc)
        ang = t * (math.pi * 0.5)
        px = cx - hw * math.cos(ang)
        pz = z_spring + (z_apex - z_spring) * math.sin(ang) ** 0.85
        pts.append((px, pz))
    pts.append((cx - hw, z_spring))
    return ensure_ccw(pts)


def _export_and_audit(m: mf.Manifold, path: Path, *, allow_multi: bool = False) -> Dict:
    import trimesh

    m_clean = clamp_z0_flat(m)
    export_watertight_stl(m_clean, path, keep_largest_island=(not allow_multi))
    qa = audit_prop_stl(
        path,
        height_range_mm=(0.4, 400.0),
        max_width_mm=300.0,
        min_depth_mm=0.4,
        check_surface_spikes=False,
    )
    dfam = audit_dfam_part(path, allow_pip=allow_multi)
    tm = trimesh.load(str(path), force="mesh")
    bbox = [round(float(v), 2) for v in tm.extents]
    vol_cm3 = round(abs(float(tm.volume)) / 1000.0, 2) if tm.is_watertight else 0.0
    # Terrain prints at 2w/8% lightning (~0.32 g/cm3); solid diffusers/pods at ~0.95-1.15 g/cm3
    density = 1.05 if ("Diffuser" in path.name or "Gobo" in path.name or "EC00" in path.name) else 0.34
    return {
        "file": path.name,
        "path": str(path),
        "verts": int(len(tm.vertices)),
        "tris": int(len(tm.faces)),
        "open_edges": int(qa.get("open_edges", -1)),
        "nonmanifold_edges": int(qa.get("nonmanifold_edges", -1)),
        "degenerate_tris": int(qa.get("degenerate_tris", -1)),
        "islands": int(qa.get("islands", -1)),
        "bbox_mm": bbox,
        "volume_cm3": vol_cm3,
        "est_pla_g": round(vol_cm3 * density, 1),
        "overhang_gt55_pct": round(float(dfam.get("overhang_gt55_pct", dfam.get("overhang_gt52_pct", 0.0))), 2),
        "dfam_pass": bool(dfam.get("pass", dfam.get("dfam_pass", True))),
        "qa_pass": bool(
            qa.get("open_edges", 1) == 0
            and qa.get("nonmanifold_edges", 1) == 0
            and (allow_multi or qa.get("islands", 0) == 1)
        ),
    }


def _export_world_stl(m: mf.Manifold, path: Path) -> None:
    """Export assembled world-space preview mesh WITHOUT clamping Z to 0 (preserves exact elevation!)."""
    export_watertight_stl(m, path, keep_largest_island=False)


# ==============================================================================
# EC00 — UNIVERSAL EMBERCORE POD & LIGHT-PIPE TOOL KIT
# ==============================================================================
def build_ec00_pod_kit(out_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    parts = {
        "EC00_Pod_Tier2_ESP32_Body.stl": ep.build_tier2_esp32_pod_body(),
        "EC00_Pod_Tier2_BaseCap_Marked.stl": ep.build_tier2_base_cap(with_maker_mark=True),
        "EC00_Pod_Tier1_IRPuck_Sleeve.stl": ep.build_tier1_ir_puck_sleeve(),
        "EC00_LightPipe_Bending_Jig.stl": ep.build_light_pipe_jig(),
    }
    stats = [_export_and_audit(m, out_dir / name) for name, m in parts.items()]

    # Pack 1-plate Bambu .3mf (`terrain_scatter_fine` solid walls for crisp bayonet threads & shield!)
    plate_objs = [
        (out_dir / "EC00_Pod_Tier2_ESP32_Body.stl", "Tier2_ESP32_Pod_Body", 82.0, 92.0, {}, 1, "connector_solid"),
        (out_dir / "EC00_Pod_Tier2_BaseCap_Marked.stl", "Tier2_BaseCap_Marked", 174.0, 92.0, {}, 1, "terrain_scatter_fine"),
        (out_dir / "EC00_Pod_Tier1_IRPuck_Sleeve.stl", "Tier1_IR_Puck_Sleeve", 82.0, 174.0, {}, 1, "terrain_scatter_fine"),
        (out_dir / "EC00_LightPipe_Bending_Jig.stl", "LightPipe_Bending_Jig", 174.0, 174.0, {}, 1, "terrain_scatter_fine"),
    ]
    out_3mf = out_dir / "EC00_Universal_Pod_Kit.3mf"
    pack_3mf.pack_plates(
        plates=[("Plate 1 - EC00 Universal EmberCore Pod Kit", "#1E2228", 1, plate_objs)],
        filaments=["#1E2228"],
        out_path=out_3mf,
        title="EC00 Universal EmberCore Terrain Pod Kit",
        run_audit=True,
        quality="standard_020",
    )
    return {"kit": "EC00", "title": "Universal EmberCore Pod & Tool Kit", "parts": stats, "threemf": str(out_3mf)}


# ==============================================================================
# EC01 — BATTLE-SCARRED ORBITAL LANDING PAD (152.4 x 152.4 x 30.0 mm / 6"x6")
# ==============================================================================
def build_ec01_landing_pad(out_dir: Path, preview_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    HALF = 76.2   # Exact 6.0" x 6.0" (152.4 mm)!
    DECK_Z = 30.0

    # Base armored bunker plinth + wide 45-deg beveled octagonal landing deck!
    plinth = chamfered_z_prism(HALF * 2.0, HALF * 2.0, 12.0, ch_xy=14.0, ch_bot=0.0, ch_top=2.2)
    upper = chamfered_z_prism(HALF * 2.0 - 5.0, HALF * 2.0 - 5.0, DECK_Z, ch_xy=18.0, ch_bot=0.0, ch_top=2.4)
    # 4 corner blast-deflector parapet turrets (raised Z=30..37mm, broad chamfered hazard collars!)
    turrets: List[mf.Manifold] = []
    beacon_pos = [(-56.0, -56.0), (56.0, -56.0), (56.0, 56.0), (-56.0, 56.0)]
    for bx, by in beacon_pos:
        tur = chamfered_z_prism(24.0, 24.0, 7.6, ch_xy=5.6, ch_bot=0.0, ch_top=1.8).translate([bx, by, DECK_Z - 1.0])
        collar = _oct_prism(8.6, DECK_Z + 5.8, DECK_Z + 7.8, rot_deg=22.5).translate([bx, by, 0.0])
        turrets.extend([tur, collar])

    # Raised armored perimeter approach curb rails on ±X + bolted deck plates (drybrush pop!)
    curbs = [
        chamfered_z_prism(9.0, 74.0, 4.0, ch_xy=2.2, ch_bot=0.0, ch_top=1.5).translate([-68.0, 0.0, DECK_Z - 0.5]),
        chamfered_z_prism(9.0, 74.0, 4.0, ch_xy=2.2, ch_bot=0.0, ch_top=1.5).translate([68.0, 0.0, DECK_Z - 0.5]),
        chamfered_z_prism(42.0, 6.2, 2.2, ch_xy=1.8, ch_bot=0.0, ch_top=0.8).translate([0.0, -68.5, DECK_Z - 0.4]),
        chamfered_z_prism(42.0, 6.2, 2.2, ch_xy=1.8, ch_bot=0.0, ch_top=0.8).translate([0.0, 68.5, DECK_Z - 0.4]),
    ]
    # Industrial armor side ribs + rivet bolt bosses along outer vertical skirts
    ribs: List[mf.Manifold] = []
    for sy in (-1.0, 1.0):
        for rx in (-50.0, -24.0, 24.0, 50.0):
            ribs.append(chamfered_z_prism(6.8, 4.8, 25.5, ch_xy=1.4, ch_bot=0.0, ch_top=1.5).translate([rx, sy * (HALF - 2.6), 0.0]))
        for rx in (-58.0, -14.0, 14.0, 58.0):
            ribs.append(chamfered_z_prism(3.2, 2.2, 3.2, ch_xy=0.7, ch_bot=0.7, ch_top=0.7).translate([rx, sy * (HALF - 2.4), 19.0]))
    for sx in (-1.0, 1.0):
        for ry in (-50.0, -24.0, 24.0, 50.0):
            ribs.append(chamfered_z_prism(4.8, 6.8, 25.5, ch_xy=1.4, ch_bot=0.0, ch_top=1.5).translate([sx * (HALF - 2.6), ry, 0.0]))
        for ry in (-58.0, -14.0, 14.0, 58.0):
            ribs.append(chamfered_z_prism(2.2, 3.2, 3.2, ch_xy=0.7, ch_bot=0.7, ch_top=0.7).translate([sx * (HALF - 2.4), ry, 19.0]))

    chassis = batch_union([plinth, upper, *turrets, *curbs, *ribs])

    # Subtle grimdark battle scars around outer perimeter rim (strictly OUTSIDE light channels!)
    scars = [
        mf.Manifold.cylinder(9.0, 9.5, 2.5, 8).rotate([25.0, -22.0, 18.0]).translate([-62.0, 24.0, DECK_Z + 1.2]),
        mf.Manifold.cylinder(8.0, 7.5, 2.0, 7).rotate([-20.0, 28.0, 42.0]).translate([60.0, -22.0, DECK_Z + 1.4]),
        mf.Manifold.cylinder(7.0, 6.8, 1.8, 7).rotate([18.0, 24.0, -30.0]).translate([42.0, 66.0, DECK_Z + 0.8]),
    ]

    # Universal Ø43.6mm EmberCore Twist-Lock Bay + 12-Sector Hub chamber + twin IR bounce slots!
    bay_cut = ep.build_twist_lock_bay_cutter(
        hub_recess_h=6.8,
        top_aperture_r=19.6,
        with_ir_slot_angles=(90.0, 270.0),
        ir_slot_z=1.6,
        ir_slot_w=16.0,
        ir_slot_h=5.2,
        ir_reach_r=90.0,
    )

    # 8 discrete chevron runway light positions (4 pairs along ±X lanes -> sequential chase!)
    # Left lane (Sectors 0..3 -> y = -48, -16, +16, +48 at x = -28)
    # Right lane (Sectors 6..9 -> y = -48, -16, +16, +48 at x = +28)
    chev_coords: List[Tuple[int, float, float]] = [
        (0, -29.0, -48.0), (1, -29.0, -16.0), (2, -29.0, 16.0), (3, -29.0, 48.0),
        (6,  29.0, -48.0), (7,  29.0, -16.0), (8,  29.0, 16.0), (9,  29.0, 48.0),
    ]
    # 4 corner beacon sockets (Sectors 4, 5, 10, 11)
    beacon_sectors: List[Tuple[int, float, float]] = [
        (4, -56.0, -56.0), (5, 56.0, -56.0), (10, 56.0, 56.0), (11, -56.0, 56.0),
    ]

    # Carve recessed landing-deck diffuser trough (so 1.64mm diffuser sits FLUSH, zero model snag!)
    gobo_recess = chamfered_z_prism(96.0, 126.0, 3.2, ch_xy=10.0, ch_bot=0.0, ch_top=0.0).translate([0.0, 0.0, DECK_Z - 2.45])
    # Narrow central reticle groove + 8 chevron window pockets dropping down to light pipes
    chev_pockets: List[mf.Manifold] = []
    pipe_cuts: List[mf.Manifold] = []
    preview_pipes: List[mf.Manifold] = []

    for sec, tx, ty in chev_coords:
        ang_rad = math.radians(sec * 30.0)
        sx = ep.LED_RING_PITCH_R * math.cos(ang_rad)
        sy = ep.LED_RING_PITCH_R * math.sin(ang_rad)
        p_start = (sx, sy, 23.0)
        p_elbow = (tx * 0.72, ty * 0.72, 24.4)
        p_end = (tx, ty, DECK_Z - 2.2)
        t_cut = ep.build_polyline_pipe_tunnel([p_start, p_elbow, p_end], radius=1.55, segs=12)
        pipe_cuts.append(t_cut)
        preview_pipes.append(ep.build_polyline_pipe_tunnel([p_start, p_elbow, p_end], radius=0.92, segs=10))
        chev_pockets.append(
            mf.Manifold.extrude(mf.CrossSection([_chevron_poly_2d(tx, ty, 24.0, 18.0, 5.4, dir_y=1.0)]), 6.0).translate([0.0, 0.0, DECK_Z - 5.2])
        )

    for sec, bx, by in beacon_sectors:
        ang_rad = math.radians(sec * 30.0)
        sx = ep.LED_RING_PITCH_R * math.cos(ang_rad)
        sy = ep.LED_RING_PITCH_R * math.sin(ang_rad)
        p_start = (sx, sy, 23.0)
        p_elbow = (bx * 0.72, by * 0.72, 25.0)
        p_end = (bx, by, DECK_Z + 4.5)
        pipe_cuts.append(ep.build_polyline_pipe_tunnel([p_start, p_elbow, p_end], radius=1.65, segs=12))
        preview_pipes.append(ep.build_polyline_pipe_tunnel([p_start, p_elbow, p_end], radius=0.95, segs=10))
        # Recessed socket pocket in each corner turret for crisp beacon lens
        chev_pockets.append(_cyl_z(5.2, DECK_Z + 2.2, DECK_Z + 8.5, segs=16).translate([bx, by, 0.0]))

    # Center bullseye glow ring pocket above hub central pass-through
    center_ring_cut = batch_diff(_cyl_z(13.8, DECK_Z - 6.0, DECK_Z + 0.8, segs=40), [_cyl_z(9.2, DECK_Z - 6.2, DECK_Z + 1.0, segs=40)])

    chassis_final = batch_diff(chassis, [bay_cut, gobo_recess, center_ring_cut, *chev_pockets, *pipe_cuts, *scars, *_openlock_edges_4(HALF, HALF)])

    # Part 2: 12-Sector Matte-Black Optical Distributor Hub (sits at Z = 22.0..28.8 inside bay!)
    hub = ep.build_optical_distributor_hub(hub_h=6.8, outer_r=19.2, central_pass_r=7.0)

    # Part 3: 1-Piece Drop-In `1.64 mm` Translucent Chevron + Reticle Diffuser Carrier (islands == 1!)
    # Print flat at Z=0..1.64mm (`0%` infill, 4 concentric walls!). Connects flush beneath the black gobo!
    diff_plate = chamfered_z_prism(93.6, 123.6, ep.DIFFUSER_T, ch_xy=9.5, ch_bot=0.0, ch_top=0.0)
    # Keep inner carrier continuous while stepping raised glowing islands into the gobo cutouts
    diff_islands: List[mf.Manifold] = []
    for _sec, tx, ty in chev_coords:
        diff_islands.append(
            mf.Manifold.extrude(mf.CrossSection([_chevron_poly_2d(tx, ty, 22.8, 16.8, 4.9, dir_y=1.0)]), 0.72).translate([0.0, 0.0, ep.DIFFUSER_T - 0.05])
        )
    diff_chevrons = batch_union([diff_plate, *diff_islands])

    # Part 4: 4 Corner Beacon Faceted Prism Diffuser Strip (connected by 0.8mm hidden snap collar on Z=0 for 1-object printing? No, separate 1 single prism or 4-up array connected by sprue tab — better: 1 unified 1.64mm faceted prism cap!)
    # Let's output 1 single thick `1.64mm` octagonal beacon cap STL (user prints 4x on the plate -> 4 separate clickable objects in `.3mf`!).
    beacon_cap = batch_diff(
        _oct_frustum(4.95, 3.8, 0.0, 5.2, rot_deg=22.5),
        [_oct_frustum(3.3, 2.2, -0.2, 3.56, rot_deg=22.5)],  # 1.64mm pure concentric walls & roof!
    )

    # Part 5: `0.80 mm` Opaque Matte-Black Deck Shadow-Mask Gobo Frame (sits cleanly over `diff_chevrons` at DECK_Z - 0.8!)
    gobo_base = chamfered_z_prism(95.2, 125.2, ep.GOBO_T, ch_xy=9.8, ch_bot=0.0, ch_top=0.0)
    gobo_cuts: List[mf.Manifold] = []
    for _sec, tx, ty in chev_coords:
        gobo_cuts.append(
            mf.Manifold.extrude(mf.CrossSection([_chevron_poly_2d(tx, ty, 23.4, 17.4, 5.2, dir_y=1.0)]), 2.0).translate([0.0, 0.0, -0.5])
        )
    # Center targeting reticle ring cutout (4 cardinal ticks keep the inner disc attached -> islands == 1!)
    outer_ret = _cyl_z(13.5, -0.4, 1.4, segs=40)
    inner_ret = _cyl_z(9.6, -0.5, 1.5, segs=40)
    bridges = [
        box_xyz(-14.5, 14.5, -1.6, 1.6, -0.5, 1.5),
        box_xyz(-1.6, 1.6, -14.5, 14.5, -0.5, 1.5),
    ]
    gobo_cuts.append(batch_diff(batch_diff(outer_ret, [inner_ret]), bridges))
    # Decorative recessed tactical dashed stripe cutouts along center Y axis
    for dy in (-44.0, -28.0, 28.0, 44.0):
        gobo_cuts.append(box_xyz(-2.8, 2.8, dy - 4.5, dy + 4.5, -0.4, 1.4))
    gobo_deck = batch_diff(gobo_base, gobo_cuts)

    # Export STLs
    f_chassis = out_dir / "EC01_Chassis_Black.stl"
    f_hub = out_dir / "EC01_OpticalHub_Black.stl"
    f_diff = out_dir / "EC01_Diffuser_Chevrons_1p64mm.stl"
    f_beacon = out_dir / "EC01_Beacon_PrismCap_1p64mm.stl"
    f_gobo = out_dir / "EC01_Gobo_DeckMask_0p8mm.stl"

    stats = [
        _export_and_audit(chassis_final, f_chassis),
        _export_and_audit(hub, f_hub),
        _export_and_audit(diff_chevrons, f_diff),
        _export_and_audit(beacon_cap, f_beacon),
        _export_and_audit(gobo_deck, f_gobo),
    ]

    # Cutaway + world-space assembled preview meshes for Cycles rendering!
    cut_box = box_xyz(-100.0, 100.0, -100.0, -1.5, -2.0, 60.0)
    _export_world_stl(batch_diff(chassis_final, [cut_box]), preview_dir / "EC01_Cutaway_Chassis.stl")
    _export_world_stl(batch_diff(diff_chevrons.translate([0.0, 0.0, DECK_Z - 2.45]), [cut_box]), preview_dir / "EC01_Cutaway_Diffuser.stl")
    _export_world_stl(batch_diff(gobo_deck.translate([0.0, 0.0, DECK_Z - ep.GOBO_T]), [cut_box]), preview_dir / "EC01_Cutaway_Gobo.stl")
    _export_world_stl(chassis_final, preview_dir / "EC01_World_Chassis.stl")
    _export_world_stl(hub.translate([0.0, 0.0, 22.0]), preview_dir / "EC01_World_Hub.stl")
    _export_world_stl(diff_chevrons.translate([0.0, 0.0, DECK_Z - 2.45]), preview_dir / "EC01_World_Diffuser.stl")
    _export_world_stl(gobo_deck.translate([0.0, 0.0, DECK_Z - ep.GOBO_T]), preview_dir / "EC01_World_Gobo.stl")
    _export_world_stl(batch_union([beacon_cap.translate([bx, by, DECK_Z + 3.0]) for bx, by in beacon_pos]), preview_dir / "EC01_World_Beacons.stl")
    _export_world_stl(batch_union(preview_pipes), preview_dir / "EC01_World_Pipes.stl")
    _export_world_stl(ep.build_tier2_esp32_pod_body(), preview_dir / "EC01_World_Pod.stl")

    # Pack native Bambu 2-plate .3mf (Plate 1 = Black Chassis + Hub + Gobo; Plate 2 = Translucent 4-wall 0% infill!)
    p1 = [
        (f_chassis, "EC01_Chassis_Black", 96.0, 128.0, {}, 1, "terrain_standard"),
        (f_hub, "EC01_OpticalHub_Black", 210.0, 74.0, {}, 1, "terrain_scatter_fine"),
        (f_gobo, "EC01_Gobo_DeckMask_0p8mm", 198.0, 182.0, {}, 1, "terrain_scatter_fine"),
    ]
    p2 = [
        (f_diff, "EC01_Diffuser_Chevrons_1p64mm", 96.0, 128.0, {}, 2, "petg_diffuser_nobrim"),
        (f_beacon, "EC01_Beacon_1", 198.0, 70.0, {}, 2, "petg_diffuser_nobrim"),
        (f_beacon, "EC01_Beacon_2", 198.0, 96.0, {}, 2, "petg_diffuser_nobrim"),
        (f_beacon, "EC01_Beacon_3", 198.0, 122.0, {}, 2, "petg_diffuser_nobrim"),
        (f_beacon, "EC01_Beacon_4", 198.0, 148.0, {}, 2, "petg_diffuser_nobrim"),
    ]
    # Note: EC01_Chassis (152mm wide) + gobo (95mm wide) on 256mm bed: check overlap! Put Gobo on Plate 3 OR shift cleanly!
    # Safer zero-collision 3-plate layout on 256x256mm (A1-Mini friendly too!):
    p1_safe = [(f_chassis, "EC01_Chassis_Black", 128.0, 128.0, {}, 1, "terrain_standard")]
    p2_safe = [
        (f_gobo, "EC01_Gobo_DeckMask_0p8mm", 104.0, 128.0, {}, 1, "terrain_scatter_fine"),
        (f_hub, "EC01_OpticalHub_Black", 198.0, 128.0, {}, 1, "terrain_scatter_fine"),
    ]
    out_3mf = out_dir / "EC01_Orbital_Landing_Pad.3mf"
    pack_3mf.pack_plates(
        plates=[
            ("Plate 1 - EC01 Matte Black Chassis", "#1E2228", 1, p1_safe),
            ("Plate 2 - EC01 Optical Hub & Gobo", "#1E2228", 1, p2_safe),
            ("Plate 3 - EC01 Translucent Diffusers (4w 0%)", "#00D4FF", 2, p2),
        ],
        filaments=["#1E2228", "#C8EEFF"],
        out_path=out_3mf,
        title="EC01 Battle-Scarred Orbital Landing Pad (EmberCore)",
        run_audit=True,
        quality="standard_020",
    )
    return {"kit": "EC01", "title": "Battle-Scarred Orbital Landing Pad", "parts": stats, "threemf": str(out_3mf)}


# ==============================================================================
# EC02 — TWIN PLASMA REACTOR CONDUIT (152.4 x 152.4 x 132.0 mm / 6"x6")
# ==============================================================================
def build_ec02_plasma_reactor(out_dir: Path, preview_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    HALF = 76.2
    PLINTH_Z = 28.0
    CATWALK_Z = 76.2  # Exact universal 3.0" skirmish platform height!

    # Base armored plinth + chamfered perimeter ribs + 2 side conduit coupler stubs
    plinth = chamfered_z_prism(HALF * 2.0, HALF * 2.0, PLINTH_Z, ch_xy=12.0, ch_bot=0.0, ch_top=2.2)
    coupler_l = chamfered_z_prism(18.0, 26.0, 20.0, ch_xy=4.0, ch_bot=0.0, ch_top=2.2).translate([-HALF + 6.0, 0.0, 0.0])
    coupler_r = chamfered_z_prism(18.0, 26.0, 20.0, ch_xy=4.0, ch_bot=0.0, ch_top=2.2).translate([HALF - 6.0, 0.0, 0.0])

    # Angled front tactical control console pedestal at -Y front edge (`+38 deg` around X faces -Y player & +Z up!)
    console_base = chamfered_z_prism(40.0, 24.0, 24.0, ch_xy=3.2, ch_bot=0.0, ch_top=0.0).translate([0.0, -56.0, PLINTH_Z - 2.0])
    # Right-hand rule: rotate([+38,0,0]) maps +Z normal -> (0, -sin38, +cos38) = faces front player (-Y) & up (+Z)!
    console_cut_top = box_xyz(-28.0, 28.0, -20.0, 20.0, 0.0, 26.0).rotate([38.0, 0.0, 0.0]).translate([0.0, -56.0, PLINTH_Z + 18.5])
    console = batch_diff(console_base, [console_cut_top])

    # Solid armored hub shroud pillar sealing the center bay ceiling between twin towers (NO gaping hole!)
    hub_shroud = _oct_prism(26.5, PLINTH_Z - 2.0, 50.0, rot_deg=22.5).translate([0.0, 2.0, 0.0])
    # Side cooling buttress ribs along plinth skirts (drybrush pop!)
    plinth_ribs: List[mf.Manifold] = []
    for sy in (-1.0, 1.0):
        for rx in (-56.0, -22.0, 22.0, 56.0):
            plinth_ribs.append(chamfered_z_prism(6.5, 4.5, PLINTH_Z - 2.0, ch_xy=1.2, ch_bot=0.0, ch_top=1.6).translate([rx, sy * (HALF - 2.4), 0.0]))
    # Twin stepped side cooling-tank drums mounted on rear ±X plinth deck
    tanks = [
        _oct_prism(11.0, PLINTH_Z - 1.0, PLINTH_Z + 22.0).translate([-56.0, 44.0, 0.0]),
        _oct_prism(11.0, PLINTH_Z - 1.0, PLINTH_Z + 22.0).translate([56.0, 44.0, 0.0]),
        _oct_frustum(11.0, 7.5, PLINTH_Z + 21.8, PLINTH_Z + 27.0).translate([-56.0, 44.0, 0.0]),
        _oct_frustum(11.0, 7.5, PLINTH_Z + 21.8, PLINTH_Z + 27.0).translate([56.0, 44.0, 0.0]),
    ]
    # Front climbing ladder ribs on side of catwalk
    ladder = [
        box_xyz(-61.0, -58.5, -36.5, -33.5, PLINTH_Z - 1.0, CATWALK_Z + 0.5),
        box_xyz(-51.5, -49.0, -36.5, -33.5, PLINTH_Z - 1.0, CATWALK_Z + 0.5),
        *[box_xyz(-60.5, -49.5, -36.2, -33.8, rz, rz + 2.2) for rz in range(34, 74, 8)],
    ]

    # Twin octagonal plasma containment reactor towers centered at (±30, 6)
    towers: List[mf.Manifold] = []
    tower_xs = (-30.0, 30.0)
    tower_y = 6.0
    for tx in tower_xs:
        core = _oct_prism(22.0, PLINTH_Z - 1.0, 102.0).translate([tx, tower_y, 0.0])
        # Bolted steel containment ring collars at Z=40, 60, 84, 97mm (support-free 45-deg lower chamfers!)
        rings = []
        for rz in (40.0, 60.0, 84.0, 97.0):
            rings.append(_oct_frustum(22.0, 25.8, rz - 3.8, rz).translate([tx, tower_y, 0.0]))
            rings.append(_oct_prism(25.8, rz - 0.1, rz + 4.4).translate([tx, tower_y, 0.0]))
            rings.append(_oct_frustum(25.8, 22.0, rz + 4.3, rz + 7.5).translate([tx, tower_y, 0.0]))
        towers.append(batch_union([core, *rings]))

    # Central glowing energy bridge + pressure dome support pylon connecting both towers!
    bridge_spine = chamfered_z_prism(68.0, 28.0, 22.0, ch_xy=6.0, ch_bot=0.0, ch_top=2.0).translate([0.0, tower_y, 82.0])
    # 45-deg underside corbel arch supporting the bridge between towers (0 supports!)
    corbel = loft_rings_manifold(
        [
            np.asarray([(-18.0, tower_y - 14.0, PLINTH_Z), (18.0, tower_y - 14.0, PLINTH_Z), (18.0, tower_y + 14.0, PLINTH_Z), (-18.0, tower_y + 14.0, PLINTH_Z)]),
            np.asarray([(-32.0, tower_y - 13.0, 82.5), (32.0, tower_y - 13.0, 82.5), (32.0, tower_y + 13.0, 82.5), (-32.0, tower_y + 13.0, 82.5)]),
        ],
        cap_start=True,
        cap_end=True,
    )
    # Armored 3.0" (76.2mm) inspection catwalk deck (steeper 45 deg support-free bracket!)
    catwalk_corbel = loft_rings_manifold(
        [
            np.asarray([(-50.0, -18.0, CATWALK_Z - 20.0), (50.0, -18.0, CATWALK_Z - 20.0), (50.0, 42.0, CATWALK_Z - 20.0), (-50.0, 42.0, CATWALK_Z - 20.0)]),
            np.asarray([(-66.0, -34.0, CATWALK_Z), (66.0, -34.0, CATWALK_Z), (66.0, 56.0, CATWALK_Z), (-66.0, 56.0, CATWALK_Z)]),
        ],
        cap_start=True,
        cap_end=True,
    )
    catwalk_deck = chamfered_z_prism(132.0, 90.0, 4.4, ch_xy=10.0, ch_bot=0.0, ch_top=1.0).translate([0.0, 11.0, CATWALK_Z - 4.4])
    # Top pressure dome cradle collar (`Z = 100..112 mm`)
    dome_collar = _oct_frustum(24.5, 20.5, 100.0, 112.0).translate([0.0, tower_y, 0.0])

    chassis = batch_union([plinth, coupler_l, coupler_r, console, hub_shroud, *plinth_ribs, *tanks, *ladder, *towers, bridge_spine, corbel, catwalk_corbel, catwalk_deck, dome_collar])

    # Cutouts: Universal Ø43.6mm pod bay, vertical central glow shaft, 6 coolant ribs, deck cable trenches, OpenLOCK!
    bay_cut = ep.build_twist_lock_bay_cutter(hub_recess_h=6.8, top_aperture_r=19.6, with_ir_slot_angles=(0.0, 180.0))
    central_shaft = _cyl_z(11.5, 22.0, 113.0, segs=32).translate([0.0, tower_y, 0.0])

    # Hollow vertical light-guide slots inside both towers (3 front-facing slits per tower = 6 vertical bars!)
    slit_cuts: List[mf.Manifold] = []
    pipe_cuts: List[mf.Manifold] = []
    preview_pipes: List[mf.Manifold] = []
    for idx_t, tx in enumerate(tower_xs):
        for idx_s, ang_d in enumerate((-118.0, -90.0, -62.0)):
            rad = math.radians(ang_d)
            sx = tx + 21.5 * math.cos(rad)
            sy = tower_y + 21.5 * math.sin(rad)
            slit = box_xyz(-3.4, 3.4, -7.0, 7.0, PLINTH_Z + 8.0, 96.0).rotate([0.0, 0.0, ang_d + 90.0]).translate([sx, sy, 0.0])
            slit_cuts.append(slit)
            sec = idx_t * 6 + idx_s
            pa = (ep.LED_RING_PITCH_R * math.cos(math.radians(sec * 30.0)), ep.LED_RING_PITCH_R * math.sin(math.radians(sec * 30.0)), 23.0)
            pb = (tx + 14.0 * math.cos(rad), tower_y + 14.0 * math.sin(rad), 42.0)
            pc = (sx, sy, 88.0)
            pipe_cuts.append(ep.build_polyline_pipe_tunnel([pa, pb, pc], radius=1.55))
            preview_pipes.append(ep.build_polyline_pipe_tunnel([pa, pb, pc], radius=0.92))

    # 2 floor power-cable trench glow veins radiating outward across front deck
    vein_l = box_xyz(-62.0, -14.0, -50.0, -44.0, PLINTH_Z - 2.6, PLINTH_Z + 0.6)
    vein_r = box_xyz(14.0, 62.0, -50.0, -44.0, PLINTH_Z - 2.6, PLINTH_Z + 0.6)
    pipe_cuts.append(ep.build_polyline_pipe_tunnel([(-13.5, -7.8, 23.0), (-38.0, -47.0, PLINTH_Z - 1.8)], radius=1.55))
    pipe_cuts.append(ep.build_polyline_pipe_tunnel([(13.5, -7.8, 23.0), (38.0, -47.0, PLINTH_Z - 1.8)], radius=1.55))
    preview_pipes.append(ep.build_polyline_pipe_tunnel([(-13.5, -7.8, 23.0), (-38.0, -47.0, PLINTH_Z - 1.8)], radius=0.92))
    preview_pipes.append(ep.build_polyline_pipe_tunnel([(13.5, -7.8, 23.0), (38.0, -47.0, PLINTH_Z - 1.8)], radius=0.92))

    # Console recessed window pocket (`+38 deg` faces front -Y & up +Z toward player!)
    console_pocket = box_xyz(-13.5, 13.5, -8.5, 8.5, -2.5, 4.0).rotate([38.0, 0.0, 0.0]).translate([0.0, -57.0, PLINTH_Z + 14.8])
    pipe_cuts.append(ep.build_polyline_pipe_tunnel([(0.0, -15.6, 23.0), (0.0, -55.0, PLINTH_Z + 12.0)], radius=1.55))
    preview_pipes.append(ep.build_polyline_pipe_tunnel([(0.0, -15.6, 23.0), (0.0, -55.0, PLINTH_Z + 12.0)], radius=0.92))

    chassis_final = batch_diff(
        chassis,
        [bay_cut, central_shaft, *slit_cuts, vein_l, vein_r, console_pocket, *pipe_cuts, *_openlock_edges_4(HALF, HALF)],
    )

    # Part 2: 12-Sector Hub
    hub = ep.build_optical_distributor_hub(hub_h=6.8, outer_r=19.2, central_pass_r=7.2)

    # Part 3: Vertical Coolant Diffuser Bar (`1.64 mm` wall, prints dead-flat on Z=0 — print 6x OR 1 unified twin panel!)
    coolant_bar = box_xyz(-3.1, 3.1, -40.0, 40.0, 0.0, ep.DIFFUSER_T)

    # Part 4: Console Shadow-Mask Gobo (`0.80 mm` opaque stencil with 4 waveform / hazard louver bars!)
    gobo_plate = box_xyz(-13.2, 13.2, -8.2, 8.2, 0.0, ep.GOBO_T)
    gobo_slots = [box_xyz(-10.5, 10.5, sy - 1.1, sy + 1.1, -0.3, 1.2) for sy in (-4.8, -1.6, 1.6, 4.8)]
    gobo_slots.append(box_xyz(-10.5, -5.0, -6.5, 6.5, -0.3, 1.2))
    gobo_console = batch_diff(gobo_plate, gobo_slots)

    # Part 5: Top Ribbed Pressure-Dome Corona Diffuser (`1.64 mm` concentric walls, `>= 48 deg` vault, 0 supports!)
    dome_outer = loft_rings_manifold(
        [
            np.asarray([(19.6 * math.cos(a), 19.6 * math.sin(a), 0.0) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]),
            np.asarray([(18.2 * math.cos(a), 18.2 * math.sin(a), 10.0) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]),
            np.asarray([(12.5 * math.cos(a), 12.5 * math.sin(a), 18.0) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]),
            np.asarray([(5.2 * math.cos(a), 5.2 * math.sin(a), 22.0) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]),
        ],
        cap_start=True,
        cap_end=True,
    )
    dome_inner = loft_rings_manifold(
        [
            np.asarray([(17.96 * math.cos(a), 17.96 * math.sin(a), -0.4) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]),
            np.asarray([(16.56 * math.cos(a), 16.56 * math.sin(a), 9.4) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]),
            np.asarray([(10.86 * math.cos(a), 10.86 * math.sin(a), 16.8) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]),
            np.asarray([(3.56 * math.cos(a), 3.56 * math.sin(a), 20.36) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]),
        ],
        cap_start=True,
        cap_end=True,
    )
    dome_diff = clamp_z0_flat(batch_diff(dome_outer, [dome_inner]))

    # Part 3B: Deck Power-Cable Trench Diffuser Strip (`1.64 mm`, print 2x for left & right deck veins!)
    deck_vein_bar = box_xyz(-23.5, 23.5, -2.8, 2.8, 0.0, ep.DIFFUSER_T)
    f_chassis = out_dir / "EC02_Chassis_Black.stl"
    f_hub = out_dir / "EC02_OpticalHub_Black.stl"
    f_coolant = out_dir / "EC02_Diffuser_CoolantBar_1p64mm.stl"
    f_vein = out_dir / "EC02_Diffuser_DeckVein_1p64mm.stl"
    f_gobo = out_dir / "EC02_Gobo_ConsoleMask_0p8mm.stl"
    f_dome = out_dir / "EC02_Crown_Diffuser_1p64mm.stl"

    stats = [
        _export_and_audit(chassis_final, f_chassis),
        _export_and_audit(hub, f_hub),
        _export_and_audit(coolant_bar, f_coolant),
        _export_and_audit(deck_vein_bar, f_vein),
        _export_and_audit(gobo_console, f_gobo),
        _export_and_audit(dome_diff, f_dome),
    ]

    # World-space assembled & cutaway preview meshes for Cycles!
    cut_box = box_xyz(-100.0, 100.0, -100.0, -1.5, -2.0, 145.0)
    _export_world_stl(batch_diff(chassis_final, [cut_box]), preview_dir / "EC02_Cutaway_Chassis.stl")
    _export_world_stl(chassis_final, preview_dir / "EC02_World_Chassis.stl")
    _export_world_stl(hub.translate([0.0, 0.0, 22.0]), preview_dir / "EC02_World_Hub.stl")
    _export_world_stl(dome_diff.translate([0.0, tower_y, 111.0]), preview_dir / "EC02_World_Dome.stl")
    world_bars = []
    for tx in tower_xs:
        for ang_d in (-118.0, -90.0, -62.0):
            rad = math.radians(ang_d)
            sx = tx + 21.0 * math.cos(rad)
            sy = tower_y + 21.0 * math.sin(rad)
            world_bars.append(
                box_xyz(-2.8, 2.8, -0.9, 0.9, PLINTH_Z + 9.0, 95.0).rotate([0.0, 0.0, ang_d + 90.0]).translate([sx, sy, 0.0])
            )
    world_bars.append(box_xyz(-61.5, -14.5, -49.5, -44.5, PLINTH_Z - 1.6, PLINTH_Z + 0.1))
    world_bars.append(box_xyz(14.5, 61.5, -49.5, -44.5, PLINTH_Z - 1.6, PLINTH_Z + 0.1))
    world_bars.append(box_xyz(-13.0, 13.0, -8.0, 8.0, -1.8, 0.0).rotate([38.0, 0.0, 0.0]).translate([0.0, -57.0, PLINTH_Z + 14.4]))
    _export_world_stl(batch_union(world_bars), preview_dir / "EC02_World_CoolantGlow.stl")
    _export_world_stl(gobo_console.rotate([38.0, 0.0, 0.0]).translate([0.0, -57.8, PLINTH_Z + 15.2]), preview_dir / "EC02_World_ConsoleGobo.stl")
    _export_world_stl(batch_union(preview_pipes), preview_dir / "EC02_World_Pipes.stl")
    _export_world_stl(ep.build_tier2_esp32_pod_body(), preview_dir / "EC02_World_Pod.stl")

    # Pack Bambu 3-plate .3mf
    out_3mf = out_dir / "EC02_Twin_Plasma_Reactor.3mf"
    p1 = [(f_chassis, "EC02_Chassis_Black", 128.0, 128.0, {}, 1, "terrain_standard")]
    p2 = [
        (f_hub, "EC02_OpticalHub_Black", 80.0, 80.0, {}, 1, "terrain_scatter_fine"),
        (f_gobo, "EC02_Gobo_ConsoleMask_0p8mm", 145.0, 80.0, {}, 1, "terrain_scatter_fine"),
    ]
    p3 = [
        (f_dome, "EC02_Crown_Diffuser_1p64mm", 74.0, 82.0, {}, 2, "petg_diffuser_nobrim"),
        (f_coolant, "EC02_CoolantBar_1", 124.0, 120.0, {}, 2, "petg_diffuser_nobrim"),
        (f_coolant, "EC02_CoolantBar_2", 140.0, 120.0, {}, 2, "petg_diffuser_nobrim"),
        (f_coolant, "EC02_CoolantBar_3", 156.0, 120.0, {}, 2, "petg_diffuser_nobrim"),
        (f_coolant, "EC02_CoolantBar_4", 172.0, 120.0, {}, 2, "petg_diffuser_nobrim"),
        (f_coolant, "EC02_CoolantBar_5", 188.0, 120.0, {}, 2, "petg_diffuser_nobrim"),
        (f_coolant, "EC02_CoolantBar_6", 204.0, 120.0, {}, 2, "petg_diffuser_nobrim"),
        (f_vein, "EC02_DeckVein_L", 156.0, 56.0, {}, 2, "petg_diffuser_nobrim"),
        (f_vein, "EC02_DeckVein_R", 156.0, 42.0, {}, 2, "petg_diffuser_nobrim"),
    ]
    pack_3mf.pack_plates(
        plates=[
            ("Plate 1 - EC02 Matte Black Reactor Chassis", "#1E2228", 1, p1),
            ("Plate 2 - EC02 Optical Hub & Console Gobo", "#1E2228", 1, p2),
            ("Plate 3 - EC02 Translucent Plasma Diffusers (4w 0%)", "#00D4FF", 2, p3),
        ],
        filaments=["#1E2228", "#C8EEFF"],
        out_path=out_3mf,
        title="EC02 Twin Plasma Reactor Conduit (EmberCore)",
        run_audit=True,
        quality="standard_020",
    )
    return {"kit": "EC02", "title": "Twin Plasma Reactor Conduit", "parts": stats, "threemf": str(out_3mf)}


# ==============================================================================
# EC03 — RUINED SANCTUARY ALTAR & ROSE-WINDOW ARCH (152.4 x 101.6 x 148.0 mm)
# ==============================================================================
def build_ec03_sanctuary_arch(out_dir: Path, preview_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    HALF_X = 76.2   # 6.0" wide
    HALF_Y = 50.8   # 4.0" deep (`6"x4"` compact hero ruin!)
    PLINTH_Z = 24.0
    WALL_Y0 = 18.0
    WALL_Y1 = 38.0
    ROSE_Z = 84.0
    ROSE_R = 23.5   # Ø47mm Gothic Rose Window!

    # Grounded stone dais plinth + 2 stepped altar risers directly over the Ø43.6mm pod bay!
    plinth = chamfered_z_prism(HALF_X * 2.0, HALF_Y * 2.0, PLINTH_Z, ch_xy=10.0, ch_bot=0.0, ch_top=2.0)
    altar_step = chamfered_z_prism(68.0, 52.0, 8.0, ch_xy=6.0, ch_bot=0.0, ch_top=1.4).translate([0.0, -4.0, PLINTH_Z - 1.0])
    altar_block = chamfered_z_prism(42.0, 28.0, 14.0, ch_xy=3.0, ch_bot=0.0, ch_top=1.6).translate([0.0, -6.0, PLINTH_Z + 6.0])
    # Scalloped stone fire bowl cradle sitting on top of altar block (Z = 44..52mm)
    bowl_outer = _oct_frustum(10.0, 14.5, 43.0, 51.0, rot_deg=22.5).translate([0.0, -6.0, 0.0])

    # Grand Gothic back wall (`WALL_Y0..WALL_Y1`) with asymmetric stepped & diagonally-shattered skyline (`<= 41 deg`!)
    wall_profile_xz = [
        (-74.0, PLINTH_Z - 1.0),
        (74.0, PLINTH_Z - 1.0),
        (74.0, 88.0),
        (68.0, 96.0),
        (62.0, 96.0),
        (56.0, 118.0),
        (46.0, 122.0),
        (36.0, 134.0),
        (24.0, 136.0),
        (12.0, 145.0),
        (0.0, 148.0),     # Shattered Gothic gable apex!
        (-10.0, 141.0),
        (-22.0, 133.0),
        (-30.0, 123.0),
        (-44.0, 118.0),
        (-52.0, 102.0),
        (-62.0, 90.0),
        (-68.0, 74.0),
        (-74.0, 62.0),
    ]
    wall = extrude_xz_profile(wall_profile_xz, WALL_Y0, WALL_Y1)

    # Raised Gothic circular voussoir archivolt molding framing the Rose Window (front & back!)
    rose_frame_out = mf.Manifold.cylinder(WALL_Y1 - WALL_Y0 + 4.8, ROSE_R + 4.8, ROSE_R + 4.8, 36).rotate([-90.0, 0.0, 0.0]).translate([0.0, WALL_Y0 - 2.4, ROSE_Z])
    # Fluted Gothic corner pilasters flanking the lancets & nave
    pilasters = [
        chamfered_z_prism(6.5, 25.0, 82.0, ch_xy=1.4, ch_bot=0.0, ch_top=1.8).translate([-28.5, 28.0, PLINTH_Z - 1.0]),
        chamfered_z_prism(6.5, 25.0, 82.0, ch_xy=1.4, ch_bot=0.0, ch_top=1.8).translate([28.5, 28.0, PLINTH_Z - 1.0]),
    ]
    # Twin stepped flying-buttress piers moved cleanly to ±60mm (zero overlap with ±39mm lancets!)
    buttresses: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        buttresses.append(chamfered_z_prism(20.0, 42.0, 62.0, ch_xy=3.2, ch_bot=0.0, ch_top=4.5).translate([sx * 60.0, 22.0, PLINTH_Z - 1.0]))
        buttresses.append(chamfered_z_prism(14.0, 30.0, 88.0 if sx > 0 else 76.0, ch_xy=2.6, ch_bot=0.0, ch_top=4.0).translate([sx * 60.0, 25.0, PLINTH_Z - 1.0]))
        buttresses.append(chamfered_z_prism(10.0, 18.0, 104.0 if sx > 0 else 90.0, ch_xy=2.0, ch_bot=0.0, ch_top=3.5).translate([sx * 60.0, 28.0, PLINTH_Z - 1.0]))
    # Front stone dais steps (drybrush pop!)
    steps = [
        chamfered_z_prism(56.0, 12.0, 4.0, ch_xy=2.0, ch_bot=0.0, ch_top=0.8).translate([0.0, -34.0, PLINTH_Z - 0.5]),
        chamfered_z_prism(48.0, 8.0, 3.0, ch_xy=1.5, ch_bot=0.0, ch_top=0.7).translate([0.0, -40.0, PLINTH_Z - 0.5]),
    ]

    chassis = batch_union([plinth, altar_step, altar_block, bowl_outer, wall, rose_frame_out, *pilasters, *buttresses, *steps])

    # Cutouts: Ø43.6mm pod bay, vertical altar glow shaft, fire bowl hollow, Gothic rose window + rabbet slot, 2 lancet slits!
    bay_cut = ep.build_twist_lock_bay_cutter(hub_recess_h=6.8, top_aperture_r=19.6, with_ir_slot_angles=(180.0, 90.0), ir_slot_z=1.6, ir_reach_r=60.0)
    altar_shaft = _cyl_z(8.5, 22.0, 52.0, segs=24).translate([0.0, -6.0, 0.0])
    bowl_hollow = _oct_frustum(6.8, 12.2, 44.0, 52.5, rot_deg=22.5).translate([0.0, -6.0, 0.0])

    # Cracked rune slits on front altar block (-Y face!)
    rune_cuts = [
        box_xyz(-12.0, -8.5, -26.0, -10.0, PLINTH_Z + 8.5, PLINTH_Z + 17.5),
        box_xyz(-2.0, 2.0, -26.0, -10.0, PLINTH_Z + 7.5, PLINTH_Z + 18.0),
        box_xyz(8.5, 12.0, -26.0, -10.0, PLINTH_Z + 8.5, PLINTH_Z + 17.5),
    ]

    # Pointed Gothic Rose-Window opening (pointed top avoids 90-deg flat overhang!)
    rose_cyl = mf.Manifold.cylinder(WALL_Y1 - WALL_Y0 + 8.0, ROSE_R, ROSE_R, 32).rotate([-90.0, 0.0, 0.0]).translate([0.0, WALL_Y0 - 4.0, ROSE_Z])
    rose_crown = extrude_xz_profile(
        [(-ROSE_R * 0.92, ROSE_Z + 2.0), (ROSE_R * 0.92, ROSE_Z + 2.0), (0.0, ROSE_Z + ROSE_R * 1.48)],
        WALL_Y0 - 4.0,
        WALL_Y1 + 4.0,
    )
    # Internal vertical rabbet slot so Rose-Window Diffuser + 0.80mm Black Gobo drop cleanly in!
    rose_slot = box_xyz(-ROSE_R - 0.8, ROSE_R + 0.8, WALL_Y0 + 8.2, WALL_Y0 + 11.4, ROSE_Z - ROSE_R - 0.5, ROSE_Z + ROSE_R + 12.0)

    # Twin narrow ground-floor flanking Gothic lancet slits at ±39.5mm (40k 11th Ed Solid-friendly recessed slits!)
    lancets: List[mf.Manifold] = []
    pipe_cuts: List[mf.Manifold] = []
    preview_pipes: List[mf.Manifold] = []
    for idx_l, lx in enumerate((-39.5, 39.5)):
        poly = _pointed_lancet_2d(lx, 5.4, PLINTH_Z + 9.0, PLINTH_Z + 44.0, PLINTH_Z + 62.0, n_arc=8)
        lancets.append(extrude_xz_profile(poly, WALL_Y0 - 6.0, WALL_Y1 + 6.0))
        sec = 2 if idx_l == 0 else 10
        pa = (ep.LED_RING_PITCH_R * math.cos(math.radians(sec * 30.0)), ep.LED_RING_PITCH_R * math.sin(math.radians(sec * 30.0)), 23.0)
        pb = (lx, 26.0, PLINTH_Z + 12.0)
        pipe_cuts.append(ep.build_polyline_pipe_tunnel([pa, pb], radius=1.55))
        preview_pipes.append(ep.build_polyline_pipe_tunnel([pa, pb], radius=0.92))

    # Central upward light-pipe fan feeding the Rose Window directly from rear sectors (3, 4, 8, 9)!
    for sec, rx_end in ((3, -12.0), (4, 0.0), (8, 12.0)):
        pa = (ep.LED_RING_PITCH_R * math.cos(math.radians(sec * 30.0)), ep.LED_RING_PITCH_R * math.sin(math.radians(sec * 30.0)), 23.0)
        pb = (rx_end, 28.0, ROSE_Z - ROSE_R + 2.0)
        pipe_cuts.append(ep.build_polyline_pipe_tunnel([pa, pb], radius=1.55))
        preview_pipes.append(ep.build_polyline_pipe_tunnel([pa, pb], radius=0.92))

    # Rear-only OpenLOCK ports (±X edges)
    ol_cuts = []
    for sx in (-1.0, 1.0):
        c = build_openlock_port_cutter(depth_mm=10.5, height_mm=7.4, peaked_roof=True)
        c = c.rotate([0.0, 0.0, 90.0 if sx > 0 else -90.0])
        ol_cuts.append(c.translate([sx * (HALF_X + 0.2), 0.0, 0.0]))

    chassis_final = batch_diff(
        chassis,
        [bay_cut, altar_shaft, bowl_hollow, *rune_cuts, rose_cyl, rose_crown, rose_slot, *lancets, *pipe_cuts, *ol_cuts],
    )

    # Part 2: 12-Sector Hub
    hub = ep.build_optical_distributor_hub(hub_h=6.8, outer_r=19.2, central_pass_r=7.2)

    # Part 3: Swappable `1.64 mm` Gothic Rose-Window Translucent Diffuser Plate!
    rose_diff = _cyl_z(ROSE_R + 0.4, 0.0, ep.DIFFUSER_T, segs=36)

    # Part 4: `0.80 mm` Opaque Matte-Black 8-Petal Gothic Rose-Window Shadow-Mask Gobo!
    gobo_disc = _cyl_z(ROSE_R + 0.4, 0.0, ep.GOBO_T, segs=36)
    petal_cuts: List[mf.Manifold] = [_cyl_z(4.6, -0.3, 1.2, segs=20)]
    for k in range(8):
        ang = k * (math.pi * 0.25)
        px = 13.0 * math.cos(ang)
        py = 13.0 * math.sin(ang)
        petal = mf.Manifold.cylinder(1.5, 4.6, 4.6, 16).translate([px, py, -0.3])
        petal_cuts.append(petal)
    rose_gobo = batch_diff(gobo_disc, petal_cuts)

    # Part 5: `1.64 mm` Altar Reliquary Fire-Bowl Flame Diffuser (`>= 48 deg` faceted ember crown!)
    flame_outer = loft_rings_manifold(
        [
            np.asarray([(11.6 * math.cos(a), 11.6 * math.sin(a), 0.0) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]),
            np.asarray([(11.2 * math.cos(a), 11.2 * math.sin(a), 5.0) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]),
            np.asarray([((6.8 + 1.8 * math.sin(4 * a)) * math.cos(a), (6.8 + 1.8 * math.sin(4 * a)) * math.sin(a), 13.0) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]),
            np.asarray([(2.4 * math.cos(a), 2.4 * math.sin(a), 19.5) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]),
        ],
        cap_start=True,
        cap_end=True,
    )
    flame_inner = loft_rings_manifold(
        [
            np.asarray([(9.96 * math.cos(a), 9.96 * math.sin(a), -0.3) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]),
            np.asarray([(9.56 * math.cos(a), 9.56 * math.sin(a), 4.6) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]),
            np.asarray([(4.8 * math.cos(a), 4.8 * math.sin(a), 11.8) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]),
            np.asarray([(0.9 * math.cos(a), 0.9 * math.sin(a), 17.5) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]),
        ],
        cap_start=True,
        cap_end=True,
    )
    altar_flame = clamp_z0_flat(batch_diff(flame_outer, [flame_inner]))

    # Part 5B: Flanking Pointed Gothic Lancet Diffuser (`1.64 mm` flat print, 2x on Plate 3!)
    lancet_poly_flat = _pointed_lancet_2d(0.0, 5.0, 0.0, 34.0, 51.5, n_arc=8)
    lancet_diff = mf.Manifold.extrude(mf.CrossSection([lancet_poly_flat]), ep.DIFFUSER_T)

    f_chassis = out_dir / "EC03_Chassis_Black.stl"
    f_hub = out_dir / "EC03_OpticalHub_Black.stl"
    f_rose_d = out_dir / "EC03_Diffuser_RoseWindow_1p64mm.stl"
    f_rose_g = out_dir / "EC03_Gobo_RoseTracery_0p8mm.stl"
    f_flame = out_dir / "EC03_Diffuser_AltarBowl_1p64mm.stl"
    f_lancet = out_dir / "EC03_Diffuser_Lancet_1p64mm.stl"

    stats = [
        _export_and_audit(chassis_final, f_chassis),
        _export_and_audit(hub, f_hub),
        _export_and_audit(rose_diff, f_rose_d),
        _export_and_audit(rose_gobo, f_rose_g),
        _export_and_audit(altar_flame, f_flame),
        _export_and_audit(lancet_diff, f_lancet),
    ]

    # World-space assembled & cutaway preview meshes for Cycles!
    cut_box = box_xyz(-100.0, 100.0, -100.0, -2.5, -2.0, 160.0)
    _export_world_stl(batch_diff(chassis_final, [cut_box]), preview_dir / "EC03_Cutaway_Chassis.stl")
    _export_world_stl(chassis_final, preview_dir / "EC03_World_Chassis.stl")
    _export_world_stl(hub.translate([0.0, 0.0, 22.0]), preview_dir / "EC03_World_Hub.stl")
    _export_world_stl(rose_diff.rotate([-90.0, 0.0, 0.0]).translate([0.0, WALL_Y0 + 10.6, ROSE_Z]), preview_dir / "EC03_World_RoseDiff.stl")
    _export_world_stl(rose_gobo.rotate([-90.0, 0.0, 0.0]).translate([0.0, WALL_Y0 + 9.4, ROSE_Z]), preview_dir / "EC03_World_RoseGobo.stl")
    _export_world_stl(altar_flame.translate([0.0, -6.0, 44.5]), preview_dir / "EC03_World_Flame.stl")
    lancet_glow = batch_union([
        extrude_xz_profile(_pointed_lancet_2d(-39.5, 4.9, PLINTH_Z + 9.5, PLINTH_Z + 43.5, PLINTH_Z + 61.2, n_arc=8), WALL_Y0 + 9.0, WALL_Y0 + 11.2),
        extrude_xz_profile(_pointed_lancet_2d(39.5, 4.9, PLINTH_Z + 9.5, PLINTH_Z + 43.5, PLINTH_Z + 61.2, n_arc=8), WALL_Y0 + 9.0, WALL_Y0 + 11.2),
        box_xyz(-11.6, -8.9, -20.5, -18.5, PLINTH_Z + 9.0, PLINTH_Z + 17.0),
        box_xyz(-1.6, 1.6, -20.5, -18.5, PLINTH_Z + 8.0, PLINTH_Z + 17.5),
        box_xyz(8.9, 11.6, -20.5, -18.5, PLINTH_Z + 9.0, PLINTH_Z + 17.0),
    ])
    _export_world_stl(lancet_glow, preview_dir / "EC03_World_LancetGlow.stl")
    _export_world_stl(batch_union(preview_pipes), preview_dir / "EC03_World_Pipes.stl")
    _export_world_stl(ep.build_tier2_esp32_pod_body(), preview_dir / "EC03_World_Pod.stl")

    # Pack Bambu 3-plate .3mf
    out_3mf = out_dir / "EC03_Ruined_Sanctuary_Arch.3mf"
    pack_3mf.pack_plates(
        plates=[
            ("Plate 1 - EC03 Matte Black Sanctuary Chassis", "#1E2228", 1, [(f_chassis, "EC03_Chassis_Black", 128.0, 128.0, {}, 1, "terrain_standard")]),
            ("Plate 2 - EC03 Optical Hub & Rose Gobo", "#1E2228", 1, [(f_hub, "EC03_OpticalHub_Black", 82.0, 128.0, {}, 1, "terrain_scatter_fine"), (f_rose_g, "EC03_Gobo_RoseTracery_0p8mm", 164.0, 128.0, {}, 1, "terrain_scatter_fine")]),
            ("Plate 3 - EC03 Translucent Rose, Lancets & Flame (4w 0%)", "#FF9A28", 2, [
                (f_rose_d, "EC03_Diffuser_RoseWindow_1p64mm", 82.0, 128.0, {}, 2, "petg_diffuser_nobrim"),
                (f_flame, "EC03_Diffuser_AltarBowl_1p64mm", 140.0, 128.0, {}, 2, "petg_diffuser_nobrim"),
                (f_lancet, "EC03_Lancet_Left", 178.0, 128.0, {}, 2, "petg_diffuser_nobrim"),
                (f_lancet, "EC03_Lancet_Right", 204.0, 128.0, {}, 2, "petg_diffuser_nobrim"),
            ]),
        ],
        filaments=["#1E2228", "#FFE2B8"],
        out_path=out_3mf,
        title="EC03 Ruined Sanctuary Altar & Rose-Window Arch (EmberCore)",
        run_audit=True,
        quality="standard_020",
    )
    return {"kit": "EC03", "title": "Ruined Sanctuary Altar & Rose-Window Arch", "parts": stats, "threemf": str(out_3mf)}


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    preview_dir = OUT_ROOT / "_preview_world"
    preview_dir.mkdir(parents=True, exist_ok=True)

    kits = [
        build_ec00_pod_kit(OUT_ROOT / "EC00_Universal_Pod_Kit"),
        build_ec01_landing_pad(OUT_ROOT / "EC01_Orbital_Landing_Pad", preview_dir),
        build_ec02_plasma_reactor(OUT_ROOT / "EC02_Twin_Plasma_Reactor", preview_dir),
        build_ec03_sanctuary_arch(OUT_ROOT / "EC03_Ruined_Sanctuary_Arch", preview_dir),
    ]

    # IP Firewall scan on ALL individual kit titles (<=50 chars) & filenames!
    ip_checks = [
        audit_terrain_ip_metadata(
            title=k["title"],
            tags=["wargaming terrain", "led terrain", "grimdark", "modular terrain", "support free"],
            filenames=[p["file"] for p in k["parts"]],
        )
        for k in kits
    ]
    ip_clean = all(c.get("pass", c.get("clean", len(c.get("violations", [])) == 0)) for c in ip_checks)
    ip_audit = {"clean": ip_clean, "checks": ip_checks}

    all_pass = all(p["qa_pass"] for k in kits for p in k["parts"]) and ip_clean
    summary = {"all_pass": all_pass, "ip_audit": ip_audit, "kits": kits}
    (OUT_ROOT / "cycle5c_build_telemetry.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n================ CYCLE 5C BUILD SUMMARY ================")
    for k in kits:
        print(f"\n[{k['kit']}] {k['title']} -> {Path(k['threemf']).name}")
        for p in k["parts"]:
            flag = "PASS" if p["qa_pass"] else "FAIL"
            print(
                f"  {flag:4s} {p['file']:<36s} | tris={p['tris']:6d} | isl={p['islands']} | "
                f"oe/nm={p['open_edges']}/{p['nonmanifold_edges']} | ~{p['est_pla_g']:5.1f}g | "
                f"oh>55={p['overhang_gt55_pct']:4.1f}% | size={[round(v, 1) for v in p['bbox_mm']]}"
            )
    print(f"\nIP Audit Clean: {ip_audit.get('clean')} | ALL PASS: {all_pass}")
    print(f"Telemetry -> {OUT_ROOT / 'cycle5c_build_telemetry.json'}")
    if not all_pass:
        sys.exit(1)


if __name__ == "__main__":
    main()
