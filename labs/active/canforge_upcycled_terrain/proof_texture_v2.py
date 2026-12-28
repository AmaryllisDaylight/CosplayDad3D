#!/usr/bin/env python3
"""
CanForge Stage 1+2 Hero Texture Proof (`CF01` + `CF10` — Before R4 vs. After Textured V2)
(`labs/active/canforge_upcycled_terrain/proof_texture_v2.py`)
==========================================================================================
Builds TWO 2-Stream Path A Hybrid hero proof models:
  1. `CF01_v2_textured`:
       - Stream 1 (`board_formed_concrete`, 0.23 mm OpenVDB): battered octagonal bunker hull +
         4 stepped counterfort buttresses with horizontal timber formwork lines, aggregate pitting,
         air bug-holes, chipped concrete corners & subtle battle spalls!
       - Stream 2 (crisp high-res `manifold3d`, untouched by VDB!): scalloped weld beads along
         collar/buttress roots, staggered checkerplate diamond-lozenge apron, machined washered hex bolts,
         36-seg flanged drain pipes, high-res bulkhead door w/ smooth 36-seg handwheel, and MATHEMATICALLY
         EXACT Ø66.9 mm Coke bore + 12 compliant crush-ribs carved AFTER Stream 1!
  2. `CF10_v2_textured`:
       - Stream 1 (`cast_steel_armor`, 0.21 mm OpenVDB): 96-segment anti-faceted 3-tier shingled
         pressure dome + 8 meridian ribs with heavy cast-iron mill-scale tooth, torch-cut edge wear,
         and glancing shrapnel ricochet streaks!
       - Stream 2 (crisp high-res `manifold3d`, untouched by VDB!): scalloped weld beads around dome
         base & equatorial seam, 8 washer-bolted hold-down cleats, TWIN DETAILED PRESSURE GAUGES (36-seg
         bezels, micro-screws, tick marks & needles!), 36-seg spoked valve wheel, smooth 32-seg curved
         manifold pipes, 36-seg heat-shielded triple exhaust stacks, and crisp spoked magnetic turret cupola!

Audits both via `audit_terrain_stl` (watertight 0/0/0/1, ov52, exact can-bore check!) and renders an
HONEST SIDE-BY-SIDE BEFORE (R4) vs AFTER (TEXTURED V2) 4x FLAT-SHADED MACRO + HERO SHOWDOWN SHEET!
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
from cosplaydad.config import find_blender_exe, find_drive_root

from canforge_harness import safe_embed_shield
from cosplaydad.cad.parts.canforge_primitives import (
    CAN66_BORE_R,
    CAN66_RIB_TIP_R,
    MAGNET_H,
    MAGNET_R,
    build_bolted_armor_patch,
    build_bolted_base_anchor_lugs,
    build_collar_locking_lugs,
    build_compliant_can_bore_with_ribs,
    build_recessed_louver_panel,
    build_spoked_turbine_hatch,
    build_stepped_buttress_pier,
    double_bevel_box,
    stepped_cylinder_hull,
    stepped_octagonal_hull,
)
from cosplaydad.cad.parts.industrial_surface_craft import (
    build_checkerplate_annulus,
    build_detailed_pressure_gauge,
    build_hires_90deg_elbow_pipe,
    build_hires_bulkhead_door,
    build_hires_side_pipe_stub,
    build_hires_valve_wheel,
    build_washer_hex_bolt,
    build_weld_bead_seam,
    build_weld_ring_xy,
    sculpt_industrial_openvdb,
)


def _orient_front_to_neg_y(m: mf.Manifold) -> mf.Manifold:
    return m.rotate([0.0, 0.0, -90.0])


# ==============================================================================
# HERO PROOF 1: CF01_v2_textured (Board-Formed Concrete + High-Res Welded Steel)
# ==============================================================================
def build_cf01_v2_textured() -> Tuple[mf.Manifold, Dict[str, object]]:
    H = 38.0
    SEAT_Z = 12.0

    # --- STREAM 1: Board-Formed Poured Concrete Substrate (Hull + 4 Stepped Buttresses) ---
    hull = stepped_octagonal_hull([
        (58.5, 0.0), (58.5, 5.5), (54.5, 9.5), (50.8, 32.5), (46.8, 36.0), (44.2, H),
    ], rot_deg=22.5, n_sides=8)
    s1_parts: List[mf.Manifold] = [hull]
    buttress = build_stepped_buttress_pier(depth_x=24.0, width_y=17.2, height_z=35.2, top_depth_x=9.2)
    for ang in (45.0, 135.0, 225.0, 315.0):
        s1_parts.append(buttress.translate([44.5, 0.0, 0.0]).rotate([0.0, 0.0, ang]))
    # Horizontal belt band cast in concrete
    s1_parts.append(stepped_octagonal_hull([(52.8, 17.5), (53.8, 18.8), (53.8, 21.4), (52.4, 22.8)], rot_deg=22.5, n_sides=8))

    s1_raw = batch_union(s1_parts)
    # Sculpt Stream 1 with Board-Formed Concrete OpenVDB (protect inner bore r <= 36.5 and top deck Z >= 37.3!)
    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        s1_raw,
        preset="board_formed_concrete",
        voxel_size=0.23,
        target_tris=125000,
        intensity=1.05,
        protect_cylinders=[(0.0, 0.0, 37.0)],
        protect_z_bands=[(37.2, 40.0)],
        seed=501,
    )

    # --- STREAM 2: Crisp High-Res Forged Steel Hardware (NEVER blurred by VDB!) ---
    s2_adds: List[mf.Manifold] = []
    # Smooth 72-seg machined steel upper retention collar + scalloped weld bead ring at its base!
    collar = stepped_cylinder_hull([(42.8, H - 4.0), (42.4, H + 2.2), (40.2, H + 4.8), (34.0, H + 4.8)], segs=72)
    s2_adds.append(collar)
    s2_adds.append(build_weld_ring_xy(r=42.7, z=H + 0.1, bead_r=0.82, pitch_mm=1.65, seed=502))
    s2_adds.append(build_collar_locking_lugs(r_inner=35.5, r_outer=42.8, z_base=H + 0.8, height_z=4.2, n_lugs=8, lug_w_mm=8.2, rot_offset_deg=22.5))

    # Machined washer + hex bolts around top collar & base concrete plinth anchor apron!
    wb_z = build_washer_hex_bolt(r_nut=1.05, proud_mm=0.95, axis="+Z")
    for i in range(24):
        a = math.radians(i * 15.0)
        s2_adds.append(wb_z.translate([41.1 * math.cos(a), 41.1 * math.sin(a), H + 2.2]))
    for i in range(16):
        a = math.radians(i * 22.5 + 11.25)
        s2_adds.append(wb_z.translate([54.2 * math.cos(a), 54.2 * math.sin(a), 5.5]))

    # Authentic staggered raised diamond-lozenge CHECKERPLATE top apron (NO crossing sticks!)
    s2_adds.append(build_checkerplate_annulus(r_inner=42.4, r_outer=46.6, z_top=H, pitch=4.6, stud_len=2.6, stud_w=1.0, stud_h=0.55))

    # Front high-res welded submarine bulkhead door (+X -> -Y) + weld beads flanking door jambs!
    door = build_hires_bulkhead_door(width_y=28.5, height_z=34.0, depth_x=9.8, with_brow_visor=True, with_wheel=True)
    s2_adds.append(door.translate([44.5, 0.0, 0.0]))
    for sy in (-1.0, 1.0):
        s2_adds.append(build_weld_bead_seam([(50.2, sy * 15.6, 5.5), (47.8, sy * 15.6, 33.5)], bead_r=0.85, pitch_mm=1.45, seed=510 + int(sy)))

    # Rear high-res inspection hatch + junction box + conduit
    rear_hatch = build_hires_bulkhead_door(width_y=22.5, height_z=26.5, depth_x=7.4, with_brow_visor=True, with_wheel=False)
    s2_adds.append(rear_hatch.translate([45.5, 0.0, 0.0]).rotate([0.0, 0.0, 180.0]))
    s2_adds.append(double_bevel_box(6.5, 11.0, 13.0, ch_bot=1.4, ch_top=1.0).translate([48.5, 16.5, 12.0]).rotate([0.0, 0.0, 180.0]))
    s2_adds.append(mf.Manifold.cylinder(22.0, 2.2, 2.2, 24).translate([50.2, 16.5, 0.0]).rotate([0.0, 0.0, 180.0]))

    # High-res 36-seg flanged drain pipes + recessed armored louvers + bolted steel patches + weld beads!
    pipe = build_hires_side_pipe_stub(length_x=18.5, pipe_r=5.5, z_center=13.0)
    louver = build_recessed_louver_panel(width_y=18.5, height_z=10.5, depth_x=4.4, n_slats=4)
    patch = build_bolted_armor_patch(width_y=13.5, height_z=13.0, thick_x=2.2, n_bolts_y=2, n_bolts_z=2)
    for ang in (90.0, 270.0):
        s2_adds.append(pipe.translate([45.2, 0.0, 0.0]).rotate([0.0, 0.0, ang]))
        s2_adds.append(louver.translate([46.2, 0.0, 22.8]).rotate([0.0, 0.0, ang]))
        for sy in (-13.5, 13.5):
            s2_adds.append(patch.translate([46.8, sy, 10.5]).rotate([0.0, 0.0, ang]))

    # Scalloped weld beads along the base edges of all 4 diagonal concrete/steel buttresses!
    for ang in (45.0, 135.0, 225.0, 315.0):
        for sy in (-1.0, 1.0):
            s2_adds.append(
                build_weld_bead_seam([(52.0, sy * 8.8, 5.4), (68.0, sy * 8.8, 5.4)], bead_r=0.85, pitch_mm=1.55, seed=520)
                .rotate([0.0, 0.0, ang])
            )

    # Combine Stream 1 (Sculpted Concrete) + Stream 2 (Crisp Forged Steel), THEN carve exact Coke bore!
    combined = batch_union([s1_sculpted] + s2_adds)
    bore_cut, ribs_add = build_compliant_can_bore_with_ribs(
        CAN66_BORE_R, CAN66_RIB_TIP_R, z_start=SEAT_Z, z_end=H + 5.4, n_ribs=12, lead_in_top=True
    )
    ballast_cut = mf.Manifold.cylinder(SEAT_Z - 3.4, 24.0, 24.0, 48).translate([0.0, 0.0, 3.6])
    body = batch_diff(combined, [bore_cut, ballast_cut])
    body = _orient_front_to_neg_y(batch_union([body, ribs_add]))
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=22.0)
    return body, {"vdb_stats": vdb_stats}


# ==============================================================================
# HERO PROOF 2: CF10_v2_textured (Cast-Steel Shingled Dome + High-Res Gauges/Pipes)
# ==============================================================================
def build_cf10_v2_textured() -> Tuple[mf.Manifold, Dict[str, object]]:
    BASE_R = 42.5
    DOME_R = 36.5
    CROWN_Z = 40.5

    # --- STREAM 1: 96-Segment Anti-Faceted Cast-Steel Shingled Reactor Dome (Pure Dome Shell!) ---
    dome = stepped_cylinder_hull([
        (BASE_R, 0.0), (BASE_R, 4.8), (BASE_R - 2.4, 7.0), (DOME_R + 1.8, 7.0),
        (DOME_R + 0.4, 15.0), (DOME_R - 1.0, 15.8),
        (DOME_R + 0.6, 17.8), (DOME_R + 0.6, 20.0),
        (DOME_R - 3.6, 24.5), (DOME_R - 5.0, 25.4), (DOME_R - 4.4, 26.8),
        (DOME_R - 11.4, 33.5), (DOME_R - 12.8, 34.4), (DOME_R - 12.4, 35.6),
        (18.0, CROWN_Z),
    ], segs=96)

    # Sculpt ONLY the shingled dome plates with refined, authentic rolled/cast-steel mill-scale grain
    # (`intensity=0.44` -> real cast tank turret grain instead of rocky stucco!) while keeping all 8
    # meridian structural ribs in crisp Stream-2 welded steel!
    s1_sculpted, vdb_stats = sculpt_industrial_openvdb(
        dome,
        preset="cast_steel_armor",
        voxel_size=0.19,
        target_tris=120000,
        intensity=0.44,
        protect_z_bands=[(0.0, 5.2), (CROWN_Z - 0.8, CROWN_Z + 5.0)],
        seed=610,
    )

    # --- STREAM 2: Crisp High-Res Forged Steel Hardware (Welded Meridian Ribs, 36-seg Pipes, Needle Gauges!) ---
    s2_adds: List[mf.Manifold] = []

    # 8 CRISP WELDED STRUCTURAL MERIDIAN RIBS (kept razor-sharp in Stream 2 so they contrast against cast dome!)
    rib_pts_xz = [
        (DOME_R - 3.0, 4.0), (DOME_R + 3.2, 4.0), (DOME_R + 2.6, 12.5),
        (DOME_R + 0.4, 19.5), (DOME_R - 4.2, 26.5), (DOME_R - 10.6, 33.2),
        (19.0, CROWN_Z - 0.8), (14.5, CROWN_Z - 0.8),
    ]
    rib = extrude_xz_profile(rib_pts_xz, -2.6, 2.6)
    for i in range(8):
        s2_adds.append(rib.rotate([0.0, 0.0, i * 45.0 + 22.5]))

    # 8 radial bolted base hold-down cleats + scalloped base weld ring!
    s2_adds.append(build_bolted_base_anchor_lugs(r_skirt=BASE_R - 0.5, n_lugs=8, lug_len=5.8, lug_w=8.6, lug_h=5.2, rot_offset_deg=22.5))
    s2_adds.append(build_weld_ring_xy(r=DOME_R + 1.9, z=7.0, bead_r=0.80, pitch_mm=1.65, seed=612))

    # Crisp machined washer + hex bolts along equatorial collar, armor bands & base flange!
    wb_x = build_washer_hex_bolt(r_nut=0.95, proud_mm=0.90, axis="+X")
    wb_z = build_washer_hex_bolt(r_nut=1.05, proud_mm=0.95, axis="+Z")
    for i in range(24):
        deg = i * 15.0 + 7.5
        a = math.radians(deg)
        s2_adds.append(wb_x.rotate([0.0, 0.0, deg]).translate([(DOME_R + 0.6) * math.cos(a), (DOME_R + 0.6) * math.sin(a), 18.8]))
        s2_adds.append(wb_x.rotate([0.0, 0.0, deg]).translate([(DOME_R - 4.2) * math.cos(a), (DOME_R - 4.2) * math.sin(a), 27.6]))
        a0 = math.radians(i * 15.0)
        s2_adds.append(wb_z.translate([(BASE_R - 2.4) * math.cos(a0), (BASE_R - 2.4) * math.sin(a0), 4.8]))
    for i in range(16):
        deg = i * 22.5 + 11.25
        a = math.radians(deg)
        s2_adds.append(wb_x.rotate([0.0, 0.0, deg]).translate([(DOME_R - 10.2) * math.cos(a), (DOME_R - 10.2) * math.sin(a), 33.2]))

    # Deep recessed armored louver vent grilles on all 4 opposing dome bays!
    louver_bay = build_recessed_louver_panel(width_y=15.5, height_z=11.0, depth_x=6.8, n_slats=4)
    upper_vent = build_recessed_louver_panel(width_y=12.5, height_z=6.8, depth_x=5.6, n_slats=2)
    for ang in (45.0, 135.0, 225.0, 315.0):
        s2_adds.append(louver_bay.translate([DOME_R - 5.6, 0.0, 8.6]).rotate([0.0, 0.0, ang]))
        s2_adds.append(upper_vent.translate([DOME_R - 10.8, 0.0, 23.2]).rotate([0.0, 0.0, ang]))

    # 3 HIGH-RES 36-SEGMENT ANGLED EXHAUST STACKS w/ heavy bolted base collars & double heat-shield rings!
    for az_deg, sc_h, sc_r in [(100.0, 28.0, 4.5), (128.0, 32.5, 5.1), (156.0, 25.5, 4.3)]:
        stack = stepped_cylinder_hull([
            (sc_r + 2.8, 0.0), (sc_r + 2.8, 4.4), (sc_r + 1.2, 6.2), (sc_r, 7.2),
            (sc_r, sc_h - 11.5), (sc_r + 1.5, sc_h - 10.2), (sc_r + 1.5, sc_h - 8.6),
            (sc_r, sc_h - 7.6), (sc_r, sc_h - 6.2), (sc_r + 1.5, sc_h - 5.0),
            (sc_r + 1.5, sc_h - 3.6), (sc_r + 0.4, sc_h - 2.6), (sc_r + 2.0, sc_h - 1.4), (sc_r + 1.4, sc_h),
        ], segs=36)
        bore = mf.Manifold.cylinder(9.5, sc_r - 1.5, sc_r - 1.5, 36).translate([0.0, 0.0, sc_h - 7.2])
        # Weld bead around stack base flange!
        w_ring = build_weld_ring_xy(r=sc_r + 2.7, z=4.3, bead_r=0.68, n_override=18, seed=620)
        stack = (batch_union([stack, w_ring]) - bore).rotate([0.0, 27.0, 0.0]).translate([21.5, 0.0, 18.0]).rotate([0.0, 0.0, az_deg])
        s2_adds.append(stack)

    # HERO FRONT CONTROL STATION: High-res console + twin 32-seg curved manifold pipes + REAL NEEDLE GAUGES + 36-seg handwheel!
    console = chamfered_z_prism(16.0, 22.5, 25.0, ch_xy=2.2, ch_top=1.8).translate([DOME_R - 1.0, 0.0, 0.0])
    s2_adds.append(console)
    # Weld beads flanking front console root!
    for sy in (-1.0, 1.0):
        s2_adds.append(build_weld_bead_seam([(DOME_R + 0.6, sy * 11.4, 5.2), (DOME_R - 1.5, sy * 11.4, 24.0)], bead_r=0.78, pitch_mm=1.4, seed=630 + int(sy)))
    for sy in (-1.0, 1.0):
        elb = build_hires_90deg_elbow_pipe(bend_r=10.5, pipe_r=3.7, z_center=9.8, straight_a=3.0, straight_b=6.5, grounded_to_z0=True)
        if sy > 0:
            elb = elb.mirror([0, 1, 0])
        s2_adds.append(elb.translate([DOME_R - 5.5, sy * 20.8, 0.0]))

    # TWIN DETAILED PRESSURE GAUGES (36-seg bezel, 6 micro-screws, scale ticks & angled needles!)
    s2_adds.append(build_detailed_pressure_gauge(bezel_r=4.2, depth_x=4.2, needle_deg=34.0).translate([DOME_R + 3.6, -5.6, 20.5]))
    s2_adds.append(build_detailed_pressure_gauge(bezel_r=4.2, depth_x=4.2, needle_deg=-52.0).translate([DOME_R + 3.6, 5.6, 20.5]))

    # Smooth 36-seg front spoked valve handwheel + machined stem boss!
    w_boss = mf.Manifold.cylinder(4.8, 3.9, 3.3, 32).rotate([0.0, 90.0, 0.0]).translate([DOME_R + 4.5, 0.0, 10.5])
    wheel = build_hires_valve_wheel(radius_mm=7.6, rim_r=1.22, n_spokes=5).rotate([0.0, 90.0, 0.0]).translate([DOME_R + 8.8, 0.0, 10.5])
    w_prop = extrude_xz_profile([(DOME_R + 2.5, 0.0), (DOME_R + 9.4, 3.6), (DOME_R + 9.4, 6.8), (DOME_R + 2.5, 6.8)], -2.0, 2.0)
    s2_adds.extend([w_boss, wheel, w_prop])

    # Crisp spoked armored turret cupola medallion + magnetic hardpoint!
    s2_adds.append(build_spoked_turbine_hatch(r_outer=18.8, r_hole=8.2, z_deck=CROWN_Z + 0.2, n_spokes=6, with_center_hub=True))
    s2_adds.append(build_weld_ring_xy(r=19.2, z=CROWN_Z + 0.2, bead_r=0.72, n_override=42, seed=640))

    combined = batch_union([s1_sculpted] + s2_adds)
    mag_cut = mf.Manifold.cylinder(MAGNET_H + 0.6, MAGNET_R, MAGNET_R, 36).translate([0.0, 0.0, CROWN_Z + 3.9 - MAGNET_H])
    body = _orient_front_to_neg_y(combined - mag_cut)
    body = keep_main_island(clamp_z0_flat(slice_above_z(body, 0.0)))
    body = safe_embed_shield(body, shield_w_mm=22.0)
    return body, {"vdb_stats": vdb_stats}


# ==============================================================================
# Side-by-Side Before (R4) vs After (V2 Textured) 4x Flat-Shaded Macro + Hero Render
# ==============================================================================
BLENDER_COMPARE_SCRIPT = r'''
import bpy, json, math, sys
from mathutils import Vector

cfg = json.loads(open(sys.argv[-1], "r", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"

scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.render.resolution_x = 840
scene.render.resolution_y = 840
scene.render.image_settings.file_format = "PNG"

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

world = bpy.data.worlds.new("CompareAudit")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.042, 0.048, 0.058, 1.0)
    bg.inputs["Strength"].default_value = 0.45

mat = bpy.data.materials.new("HonestFlatClay")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.58, 0.57, 0.54, 1.0)
bsdf.inputs["Roughness"].default_value = 0.52
bsdf.inputs["Metallic"].default_value = 0.02

for job in cfg["jobs"]:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.wm.stl_import(filepath=job["stl"])
    obj = bpy.context.active_object
    bpy.ops.object.shade_flat()
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.context.view_layer.update()

    target = Vector(job["target"])
    dist = float(job["dist"])
    az = math.radians(float(job["azim_deg"]))
    el = math.radians(float(job["elev_deg"]))

    def add_light(name, offset, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = target + Vector(offset)
        lo.rotation_euler = (target - lo.location).to_track_quat("-Z", "Y").to_euler()

    r = dist * 1.4
    e0 = r * r * 5.2
    add_light("RakeKey", (-r * 1.15, -r * 0.55, r * 0.35), e0 * 3.0, dist * 0.45, (1.0, 0.94, 0.86))
    add_light("CoolFill", (r * 1.10, -r * 0.70, r * 0.45), e0 * 0.55, dist * 0.95, (0.80, 0.89, 1.0))
    add_light("RimEdge",  (r * 0.50,  r * 0.95, r * 0.55), e0 * 1.40, dist * 0.50, (1.0, 0.92, 0.82))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = float(job.get("lens", 92.0))
    cam_d.clip_start = 0.2
    cam_d.clip_end = 5000.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    cam_o.location = (
        target.x + dist * math.cos(el) * math.sin(az),
        target.y - dist * math.cos(el) * math.cos(az),
        target.z + dist * math.sin(el),
    )
    cam_o.rotation_euler = (target - cam_o.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.filepath = job["out"]
    bpy.ops.render.render(write_still=True)
    print("CMP:", job["out"])
'''


def main() -> None:
    import sys
    cf10_only = "--cf10-only" in sys.argv
    suite_root = find_drive_root() / "Grim Dark" / "19_CanForge_Upcycled_Terrain_Suite"
    r4_stl_dir = suite_root / "04_Print_Ready_Final" / "STLs"
    proof_dir = suite_root / "05_Texture_V2_Hero_Proof"
    proof_dir.mkdir(parents=True, exist_ok=True)

    cf01_old = sorted(r4_stl_dir.glob("CF01_*.stl"))[0]
    cf10_old = sorted(r4_stl_dir.glob("CF10_*.stl"))[0]
    cf01_new = proof_dir / "CF01_v2_textured_concrete_steel.stl"
    cf10_new = proof_dir / "CF10_v2_textured_caststeel_dome.stl"

    print("\n=== STAGE 1: Building 2-Stream Path A Hybrid Textured Proof ===")
    if not cf10_only:
        t0 = time.time()
        m01, info01 = build_cf01_v2_textured()
        export_watertight_stl(m01, cf01_new, keep_largest_island=True, ground_z=True)
    else:
        info01 = {"vdb_stats": {"reused": True}}
    qa01 = audit_terrain_stl(cf01_new, TerrainAuditSpec(archetype="cf01_v2", bed="a1_mini", allow_multi_body=False, support_free_required=True, max_overhang_gt52_pct=3.5))
    print(f"  [CF01 V2] {'PASS' if qa01['terrain_pass'] else 'FAIL'} | dims={qa01['dims_mm']} | ov52={qa01['overhang_pct_gt52']:.2f}% | tris={qa01['qa']['triangles']:,} | ~{qa01['est_terrain_pla_g']:.1f}g")

    t1 = time.time()
    m10, info10 = build_cf10_v2_textured()
    export_watertight_stl(m10, cf10_new, keep_largest_island=True, ground_z=True)
    qa10 = audit_terrain_stl(cf10_new, TerrainAuditSpec(archetype="cf10_v2", bed="a1_mini", allow_multi_body=False, support_free_required=True, max_overhang_gt52_pct=3.5))
    print(f"  [CF10 V2] {'PASS' if qa10['terrain_pass'] else 'FAIL'} | dims={qa10['dims_mm']} | ov52={qa10['overhang_pct_gt52']:.2f}% | tris={qa10['qa']['triangles']:,} | ~{qa10['est_terrain_pla_g']:.1f}g | {time.time()-t1:.1f}s")

    # --- STAGE 2: Identical-Camera Before (R4) vs After (V2 Textured) 4x Macro + Hero Renders! ---
    jobs = [
        # Row 1: CF01 Overall 3/4 Hero (Before vs After)
        {"label": f"BEFORE (R4 Raw CAD) — CF01 Overall", "stl": str(cf01_old), "target": [0, 0, 20], "dist": 255, "azim_deg": -32, "elev_deg": 28, "lens": 74, "out": str(proof_dir / "01_CF01_R4_hero.png")},
        {"label": f"AFTER (V2 2-Stream Concrete+Steel) — CF01 Overall [ov={qa01['overhang_pct_gt52']:.1f}%]", "stl": str(cf01_new), "target": [0, 0, 20], "dist": 255, "azim_deg": -32, "elev_deg": 28, "lens": 74, "out": str(proof_dir / "02_CF01_V2_hero.png")},
        # Row 2: CF01 4x Flat-Shaded Raking-Light Macro (Buttress + Concrete Wall + Door + Welds)
        {"label": "BEFORE (R4) — CF01 4x Macro (Glassy Flat CAD)", "stl": str(cf01_old), "target": [18, -46, 20], "dist": 98, "azim_deg": -28, "elev_deg": 19, "lens": 95, "out": str(proof_dir / "03_CF01_R4_macro4x.png")},
        {"label": "AFTER (V2) — CF01 4x Macro (Board Concrete + Welds + Washers)", "stl": str(cf01_new), "target": [18, -46, 20], "dist": 98, "azim_deg": -28, "elev_deg": 19, "lens": 95, "out": str(proof_dir / "04_CF01_V2_macro4x.png")},
        # Row 3: CF10 Overall 3/4 Hero (Before vs After)
        {"label": f"BEFORE (R4 Raw CAD) — CF10 Overall", "stl": str(cf10_old), "target": [0, 0, 22], "dist": 210, "azim_deg": -32, "elev_deg": 27, "lens": 74, "out": str(proof_dir / "05_CF10_R4_hero.png")},
        {"label": f"AFTER (V2 2-Stream Cast-Steel) — CF10 Overall [ov={qa10['overhang_pct_gt52']:.1f}%]", "stl": str(cf10_new), "target": [0, 0, 22], "dist": 210, "azim_deg": -32, "elev_deg": 27, "lens": 74, "out": str(proof_dir / "06_CF10_V2_hero.png")},
        # Row 4: CF10 4x Flat-Shaded Raking-Light Macro (Cast Dome + Needle Gauges + 36-seg Valve + Welds)
        {"label": "BEFORE (R4) — CF10 4x Macro (Faceted Dome & Blank Holes)", "stl": str(cf10_old), "target": [6, -28, 21], "dist": 86, "azim_deg": -30, "elev_deg": 20, "lens": 95, "out": str(proof_dir / "07_CF10_R4_macro4x.png")},
        {"label": "AFTER (V2) — CF10 4x Macro (Cast Steel + Needle Gauges + 36-seg)", "stl": str(cf10_new), "target": [6, -28, 21], "dist": 86, "azim_deg": -30, "elev_deg": 20, "lens": 95, "out": str(proof_dir / "08_CF10_V2_macro4x.png")},
    ]

    blender = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        sc_p = Path(td) / "cmp.py"
        cf_p = Path(td) / "jobs.json"
        sc_p.write_text(BLENDER_COMPARE_SCRIPT, encoding="utf-8")
        cf_p.write_text(json.dumps({"jobs": jobs}, indent=2), encoding="utf-8")
        with acquire_blender_gpu_lock():
            subprocess.run([str(blender), "--background", "--python", str(sc_p), "--", str(cf_p)], check=True)

    # Compose two ultra-crisp 2x2 comparison sheets (one for CF01, one for CF10) AND copy to artifact gallery!
    art_dir = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\351a1d39-2bb6-4cb9-8a6c-875580f8be4a") / "canforge_gallery"
    art_dir.mkdir(parents=True, exist_ok=True)

    s_cf01 = proof_dir / "_SHOWDOWN_CF01_Before_vs_After_4xMacro.jpg"
    compose_grid_sheet(
        [(j["label"], open_rgb(Path(j["out"]))) for j in jobs[:4]],
        s_cf01,
        cols=2,
        tile_size=(680, 680),
        title="CF01 Texture Showdown — BEFORE (R4 Raw CAD) vs. AFTER (V2 Board-Formed Concrete + Welded Steel)",
    )
    s_cf10 = proof_dir / "_SHOWDOWN_CF10_Before_vs_After_4xMacro.jpg"
    compose_grid_sheet(
        [(j["label"], open_rgb(Path(j["out"]))) for j in jobs[4:]],
        s_cf10,
        cols=2,
        tile_size=(680, 680),
        title="CF10 Texture Showdown — BEFORE (R4 Raw CAD) vs. AFTER (V2 Cast-Steel Armor + Needle Gauges + 36-seg)",
    )

    shutil.copy2(s_cf01, art_dir / s_cf01.name)
    shutil.copy2(s_cf10, art_dir / s_cf10.name)
    for j in jobs:
        shutil.copy2(Path(j["out"]), art_dir / Path(j["out"]).name)

    report = {
        "cf01_v2": {"stl": str(cf01_new), "qa_pass": qa01["terrain_pass"], "ov52": qa01["overhang_pct_gt52"], "tris": qa01["qa"]["triangles"], "pla_g": qa01["est_terrain_pla_g"], "failures": qa01["failures"], "vdb": info01["vdb_stats"]},
        "cf10_v2": {"stl": str(cf10_new), "qa_pass": qa10["terrain_pass"], "ov52": qa10["overhang_pct_gt52"], "tris": qa10["qa"]["triangles"], "pla_g": qa10["est_terrain_pla_g"], "failures": qa10["failures"], "vdb": info10["vdb_stats"]},
        "sheets": [str(s_cf01), str(s_cf10)],
    }
    (proof_dir / "texture_proof_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\nDONE! Showdown sheets saved:")
    print("  ->", s_cf01)
    print("  ->", s_cf10)


if __name__ == "__main__":
    main()
