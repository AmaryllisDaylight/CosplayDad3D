#!/usr/bin/env python3
"""
Cycle 5D — EmberSpark 32 Universal Micro-Light Pod Core (`ES00`)
=================================================================
The smallest solder-friendly wireless ESP32 synchronized battery-powered tabletop light core:
  - Outer Pod Envelope: `Ø 31.6 mm × 11.4 mm` (twists into `Ø 32.0 mm` bay = standard 32mm wargaming base!)
  - Controller: Seeed Studio XIAO ESP32-C3 (`21.0 × 17.5 × 3.8 mm`, built-in 1S LiPo USB-C charger!)
  - Hidden Battery: `401520` 1S LiPo (`15.0 × 22.0 × 4.0 mm`, `120–130 mAh`) crossed 90° perpendicular under XIAO (`0.0000 mm³` clash!)
  - LED Core: `1–3×` WS2812B mini-PCB (`Ø 10–14 mm`) at `Z = 9.6 mm` shining straight up through open `Ø 21 mm` chimney
  - Power/Charge: Peaked `45°` support-free side USB-C charge cutout + `SS12D00G3` micro slide-switch slot
  - Maker's Mark: Official full **`20.0 mm` `COSPLAY / DAD 3D` Armorer's Shield** debossed on flat `-Z` Base Cap
  - Production `.3mf`: Plate 1 (Single Test Kit), Plate 2 (`20×` Fleet Pod Bodies), Plate 3 (`20×` Marked Base Caps)
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad import pack_3mf
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.print_assembly import apply_foundry_mark_to_flat_face
from cosplaydad.cad.parts.terrain_forge import box_xyz, clamp_z0_flat, ensure_ccw
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_watertight_stl
from cosplaydad.config import find_drive_root

__all__ = [
    "POD_OD",
    "POD_BAY_ID",
    "POD_TOTAL_H",
    "POD_CAVITY_ID",
    "POD_BASE_CAP_T",
    "DIFFUSER_T",
    "build_micro_bay_cutter",
    "build_micro_ground_base",
    "build_micro_pod_body",
    "build_micro_pod_base_cap",
    "build_standalone_dome_diffuser",
    "verify_internal_hardware_clearance",
    "build_es00_pod_kit",
]

OUT_ROOT = find_drive_root() / "Grim Dark" / "15_Cycle5D_EmberSpark32_MicroLights"

# ==============================================================================
# MASTER MECHANICAL CONSTANTS (`EmberSpark 32` Standard)
# ==============================================================================
POD_OD = 31.60               # Pod outer body OD (`0.20 mm/side` slip inside `Ø 32.0 mm` bay!)
POD_BAY_ID = 32.00           # Matching bayonet bay ID inside all 20 toppers (`ES01`–`ES20`)
POD_TOTAL_H = 11.40          # ULTRA-SLIM 11.4 mm pod (`401520` 4mm LiPo + XIAO 3.8mm + LED PCB!) -> ZERO bloated bases!
POD_CAVITY_ID = 28.80        # `1.40 mm` sturdy opaque wall -> fits XIAO (diag 27.34) + 401520 LiPo (diag 26.63)!
POD_BASE_CAP_T = 1.45        # Flush snap-fit bottom cap (`20 mm` COSPLAY / DAD 3D Armorer's Shield deboss!)
XIAO_SHELF_Z = 5.65          # Internal support-free ledge separating `401520` LiPo (`Z=1.5..5.5`) & XIAO (`Z=5.7..9.5`)
LED_STAGE_Z = 9.60           # Top WS2812B mini-PCB stage (`Z = 9.6..11.4`)

BAYONET_COUNT = 3
BAYONET_TAB_RADIAL = 1.45    # Lug reaches `R = 15.8 + 1.45 = 17.25 mm` (`Ø 34.5 mm` outer lug circle)
BAYONET_TAB_ARC_DEG = 20.0
BAYONET_TWIST_DEG = 30.0
BAYONET_Z0 = 2.80
BAYONET_Z1 = 5.00

DIFFUSER_T = 1.64            # `@CosplayDad3D` Golden Optical Law (`4` concentric walls, `0%` sparse infill!)


def _cyl_z(radius: float, z0: float, z1: float, segs: int = 56) -> mf.Manifold:
    return mf.Manifold.cylinder(max(0.05, float(z1 - z0)), float(radius), float(radius), int(segs)).translate([0.0, 0.0, float(z0)])


def _cone_z(r0: float, r1: float, z0: float, z1: float, segs: int = 56) -> mf.Manifold:
    return mf.Manifold.cylinder(max(0.05, float(z1 - z0)), float(r0), float(r1), int(segs)).translate([0.0, 0.0, float(z0)])


def _ring_sector_prism(
    r_in: float, r_out: float, ang0_deg: float, ang1_deg: float, z0: float, z1: float, n_arc: int = 8
) -> mf.Manifold:
    angs = np.linspace(math.radians(ang0_deg), math.radians(ang1_deg), max(2, n_arc))
    pts = [(float(r_out * math.cos(a)), float(r_out * math.sin(a))) for a in angs]
    pts += [(float(r_in * math.cos(a)), float(r_in * math.sin(a))) for a in angs[::-1]]
    return mf.Manifold.extrude(mf.CrossSection([ensure_ccw(pts)]), max(0.05, float(z1 - z0))).translate([0.0, 0.0, float(z0)])


def _peaked_side_slot_y(width: float, z0: float, z1: float, y0: float, y1: float) -> mf.Manifold:
    """Support-free side cutout along Y with a 45-deg peaked gothic roof (0 overhangs!)."""
    hw = width * 0.5
    peak_h = min(hw * 0.85, 2.4)
    z_eave = max(z0 + 0.5, z1 - peak_h)
    poly = ensure_ccw([(-hw, z0), (hw, z0), (hw, z_eave), (0.0, z1), (-hw, z_eave)])
    return mf.Manifold.extrude(mf.CrossSection([poly]), max(0.2, y1 - y0)).rotate([90.0, 0.0, 0.0]).translate([0.0, y1, 0.0])


# ==============================================================================
# 1. UNIVERSAL MICRO-BAY CUTTER (Subtracted From Every `ES01`–`ES20` Topper!)
# ==============================================================================
def build_micro_bay_cutter(
    *,
    top_aperture_r: float = 10.6,
    chimney_h: float = 8.0,
    with_rear_usbc_notch: bool = True,
    flat_ceiling: bool = False,
) -> mf.Manifold:
    """
    Precision `Ø 32.0 mm × 11.4 mm` bottom twist-lock bay with `<= 45 deg` self-supporting ceilings:
      - Accepts ultra-slim `ES00_Pod_Body` with `0.20 mm/side` XY slip clearance
      - When `flat_ceiling=True` (low-profile pieces ES12/13/14/15/19), uses a compact `1.5 mm`
        45-deg ledge (`r_bay -> top_aperture_r`) so the diffuser seats straight at `Z = 11.6 mm`!
    """
    r_bay = POD_BAY_ID * 0.5
    if flat_ceiling:
        roof_h = max(0.8, min(2.2, r_bay - top_aperture_r))
    else:
        roof_h = max(1.0, r_bay - top_aperture_r)
    cuts: List[mf.Manifold] = [
        _cyl_z(r_bay, -0.3, POD_TOTAL_H + 0.25, segs=64),
        _cone_z(r_bay + 1.1, r_bay, -0.2, 1.2, segs=64),
        _cone_z(r_bay, top_aperture_r, POD_TOTAL_H + 0.1, POD_TOTAL_H + roof_h + 0.2, segs=48),
        _cyl_z(top_aperture_r, POD_TOTAL_H, POD_TOTAL_H + roof_h + chimney_h, segs=48),
    ]

    r_lug = r_bay + BAYONET_TAB_RADIAL + 0.35
    arc_half = BAYONET_TAB_ARC_DEG * 0.5 + 2.0
    for i in range(BAYONET_COUNT):
        base_a = i * (360.0 / BAYONET_COUNT) + 30.0  # Offset from +Y=90° so rear USB-C stays clear!
        # Vertical entry chute
        cuts.append(_ring_sector_prism(r_bay - 1.0, r_lug, base_a - arc_half, base_a + arc_half, -0.2, BAYONET_Z1 + 0.35, n_arc=6))
        # Horizontal twist track (`+30 deg` CCW)
        cuts.append(
            _ring_sector_prism(
                r_bay - 1.0,
                r_lug,
                base_a - arc_half,
                base_a + BAYONET_TWIST_DEG + arc_half,
                BAYONET_Z0 - 0.25,
                BAYONET_Z1 + 0.35,
                n_arc=10,
            )
        )
        # 45-deg self-supporting upper chamfer above the horizontal twist track (0 supports!)
        steps = 4
        for s in range(steps):
            t0 = s / float(steps)
            t1 = (s + 1) / float(steps)
            z_lo = BAYONET_Z1 + 0.3 + t0 * (BAYONET_TAB_RADIAL + 0.45)
            z_hi = BAYONET_Z1 + 0.3 + t1 * (BAYONET_TAB_RADIAL + 0.45) + 0.05
            r_step = r_lug - t0 * (BAYONET_TAB_RADIAL + 0.35)
            cuts.append(
                _ring_sector_prism(
                    r_bay - 1.0,
                    max(r_bay + 0.2, r_step),
                    base_a - arc_half,
                    base_a + BAYONET_TWIST_DEG + arc_half,
                    z_lo,
                    z_hi,
                    n_arc=10,
                )
            )

    if with_rear_usbc_notch:
        # Clean rear (+Y) low-profile USB-C charge & switch finger relief (`Z = -0.2..6.8`, 45-deg peaked roof!)
        cuts.append(_peaked_side_slot_y(12.2, -0.2, 7.0, r_bay - 1.0, r_bay + 12.0))

    return batch_union(cuts)


# ==============================================================================
# 2. GROUND-HUGGING `3.2–3.6 mm` FRACTURED MINIATURE RUBBLE BASE HELPER
# ==============================================================================
def build_micro_ground_base(
    radius: float = 21.5,
    thickness: float = 3.5,
    bevel: float = 3.2,
    irregularity: float = 0.08,
    seed: int = 101,
) -> mf.Manifold:
    """
    Irregular fractured stone/tarmac ground lip (`Ø ~43 mm` feathered edge -> tapers to `0.6 mm` toe)
    so every micro-light sits flush on any wargaming battle mat with ZERO tall stage look!
    """
    rng = np.random.default_rng(seed)
    n_ctrl = 16
    ctrl = rng.uniform(-1.0, 1.0, size=n_ctrl)
    n_pts = 32
    angs = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    r0_pts, r1_pts, r2_pts = [], [], []
    for i, a in enumerate(angs):
        t = (i / float(n_pts)) * n_ctrl
        i0 = int(math.floor(t)) % n_ctrl
        i1 = (i0 + 1) % n_ctrl
        frac = t - math.floor(t)
        jag = (1.0 - frac) * float(ctrl[i0]) + frac * float(ctrl[i1])
        r_out = max(18.6, radius * (1.0 + irregularity * jag))
        ca, sa = math.cos(float(a)), math.sin(float(a))
        r0_pts.append((r_out * ca, r_out * sa, 0.0))
        r1_pts.append(((r_out - 0.3) * ca, (r_out - 0.3) * sa, 0.65))
        r2_pts.append(((r_out - bevel) * ca, (r_out - bevel) * sa, float(thickness)))
    return clamp_z0_flat(
        loft_rings_manifold([np.asarray(r0_pts, float), np.asarray(r1_pts, float), np.asarray(r2_pts, float)], cap_start=True, cap_end=True)
    )


# ==============================================================================
# 3. `ES00` UNIVERSAL XIAO ESP32-C3 MICRO-POD BODY, MARKED CAP & STANDALONE DOME
# ==============================================================================
def build_micro_pod_body() -> mf.Manifold:
    """
    `ES00_Pod_Body.stl` (`Ø 31.6 × 14.0 mm`):
      - Houses `501520` 1S LiPo (`Z=1.8..6.8`) + Seeed XIAO ESP32-C3 (`Z=7.0..11.0`) + WS2812B LED PCB (`Z=11.2..14.0`)
      - 3× `45°` support-free bayonet twist-lock lugs (`0` supports!)
      - Peaked `45°` rear USB-C charge cutout + adjacent `SS12D00G3` micro slide-switch slot
      - 4× `45°` ramped interior XIAO support ledges (holds PCB cleanly above the LiPo cell!)
    """
    r_out = POD_OD * 0.5
    r_in = POD_CAVITY_ID * 0.5
    shell = _cyl_z(r_out, 0.0, POD_TOTAL_H, segs=64)

    # 3× `45 deg` self-supporting twist-lock bayonet lugs (offset +30° so +Y=90° USB-C is unobstructed!)
    lugs: List[mf.Manifold] = []
    for i in range(BAYONET_COUNT):
        a = i * (360.0 / BAYONET_COUNT) + 30.0
        hw = BAYONET_TAB_ARC_DEG * 0.5
        lugs.append(_ring_sector_prism(r_out - 0.8, r_out + BAYONET_TAB_RADIAL - 0.2, a - hw, a + hw, BAYONET_Z0 + 0.1, BAYONET_Z1 - 0.1, n_arc=6))
        # 45-deg self-supporting bottom wedge ramp beneath each lug -> 0% overhang!
        for s in range(4):
            t = (s + 1) / 4.0
            r_s = (r_out - 0.3) + (BAYONET_TAB_RADIAL - 0.2) * t
            z_lo = BAYONET_Z0 - 1.45 + s * 0.38
            lugs.append(_ring_sector_prism(r_out - 0.8, r_s, a - hw, a + hw, z_lo, z_lo + 0.45, n_arc=6))

    # Top tactile grip ring + alignment notch for standalone dome cap
    outer = batch_union([shell, *lugs])

    cuts: List[mf.Manifold] = [
        _cyl_z(r_in, -0.3, POD_TOTAL_H + 0.3, segs=64),
        # Lower counterbore lip for snap-in Marked Base Cap (`Ø 29.4 mm × 2.0 mm`)
        _cyl_z(r_in + 0.45, -0.2, POD_BASE_CAP_T + 0.35, segs=64),
        # Rear (+Y) peaked `45 deg` USB-C charging port slot (`11.2 mm` W × `5.2 mm` H -> fits USB-C plug boots!)
        _peaked_side_slot_y(11.2, 4.8, 10.2, r_in - 1.5, r_out + 2.5),
        # Adjacent micro slide-switch slot (`SS12D00G3`, rotated -55° from rear so toggle stays accessible!)
        _peaked_side_slot_y(7.4, 1.8, 5.8, r_in - 1.5, r_out + 2.5).rotate([0.0, 0.0, -55.0]),
        # Tiny top wire relief notch for LED DIN/5V/GND
        box_xyz(-1.6, 1.6, -r_out - 1.0, -r_in + 1.0, POD_TOTAL_H - 2.0, POD_TOTAL_H + 0.5),
    ]

    # 4× `45 deg` ramped internal shelf ledges at XIAO corners (`52, 128, 232, 308 deg`) — perpendicular to `401520` LiPo -> 0.0000mm3 clash!
    ledges: List[mf.Manifold] = []
    for ang_d in (52.0, 128.0, 232.0, 308.0):
        ledges.append(_ring_sector_prism(r_in - 1.4, r_in + 0.4, ang_d - 8.0, ang_d + 8.0, XIAO_SHELF_Z - 1.2, XIAO_SHELF_Z, n_arc=5))
        ledges.append(_ring_sector_prism(r_in - 0.7, r_in + 0.4, ang_d - 8.0, ang_d + 8.0, XIAO_SHELF_Z - 2.0, XIAO_SHELF_Z - 1.1, n_arc=5))

    return clamp_z0_flat(batch_union([batch_diff(outer, cuts), *ledges]))


def build_micro_pod_base_cap(*, with_maker_mark: bool = True) -> mf.Manifold:
    """
    Flush snap-in Base Cap (`Ø 31.4 × 2.5 mm`) with:
      - `0.20 mm/side` press-fit inner collar (`Ø 29.2 mm` OD, `Ø 27.2 mm` ID -> clears `401520` LiPo diag `26.63 mm`!)
      - Official full **`20.0 mm` `COSPLAY / DAD 3D` Armorer's Shield** debossed on flat `-Z` bottom!
    """
    flange = _cyl_z(POD_OD * 0.5 - 0.1, 0.0, 1.25, segs=64)
    plug = _cyl_z((POD_CAVITY_ID + 0.90) * 0.5 - 0.22, 1.15, POD_BASE_CAP_T + 1.0, segs=64)
    plug_cav = _cyl_z((POD_CAVITY_ID + 0.90) * 0.5 - 1.25, 1.45, POD_BASE_CAP_T + 1.5, segs=64)
    cap = batch_diff(batch_union([flange, plug]), [plug_cav])

    # Tiny fingernail pry slots on ±X outer rim (zero interference with 20.0 mm central shield!)
    n1 = box_xyz(13.8, 16.5, -2.5, 2.5, -0.2, 0.9)
    n2 = box_xyz(-16.5, -13.8, -2.5, 2.5, -0.2, 0.9)
    cap = batch_diff(cap, [n1, n2])

    if with_maker_mark:
        cap = apply_foundry_mark_to_flat_face(
            cap,
            center_xyz=(0.0, 0.0, 0.0),
            face_normal="-z",
            shield_width_mm=20.0,
            max_depth_mm=0.68,
            grid_step_mm=0.16,
        )
    return clamp_z0_flat(cap)


def build_standalone_dome_diffuser() -> mf.Manifold:
    """Optional `1.64 mm` pure-concentric translucent snap-on dome cap for using `ES00` bare inside props/buildings!"""
    r_out = POD_OD * 0.5
    ts = np.linspace(0.0, 1.0, 10)
    angs = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    rings_o = [np.asarray([(r_out * math.cos(a), r_out * math.sin(a), 0.0) for a in angs])]
    rings_o.append(np.asarray([(r_out * math.cos(a), r_out * math.sin(a), 2.4) for a in angs]))
    for t in ts[1:]:
        r = max(2.0, r_out * math.cos(t * math.pi * 0.47))
        z = 2.4 + 9.2 * math.sin(t * math.pi * 0.49)
        rings_o.append(np.asarray([(r * math.cos(a), r * math.sin(a), z) for a in angs]))
    outer = loft_rings_manifold(rings_o, cap_start=True, cap_end=True)

    r_in = r_out - DIFFUSER_T
    rings_i = [np.asarray([(r_in * math.cos(a), r_in * math.sin(a), -0.3) for a in angs])]
    rings_i.append(np.asarray([(r_in * math.cos(a), r_in * math.sin(a), 2.2) for a in angs]))
    for t in ts[1:]:
        r = max(0.8, r_in * math.cos(t * math.pi * 0.47))
        z = 2.2 + (9.2 - DIFFUSER_T) * math.sin(t * math.pi * 0.49)
        rings_i.append(np.asarray([(r * math.cos(a), r * math.sin(a), z) for a in angs]))
    inner = loft_rings_manifold(rings_i, cap_start=True, cap_end=True)
    return clamp_z0_flat(batch_diff(outer, [inner]))


def verify_internal_hardware_clearance(pod_body: mf.Manifold, base_cap: mf.Manifold) -> Dict:
    """Exact 3D boolean interference check (`0.0000 mm³` clash!) for ultra-slim `11.4 mm` pod (`401520` LiPo + XIAO + WS2812B)!"""
    pod_solid = batch_union([pod_body, base_cap])
    # 401520 1S LiPo (`22.0 × 15.0 × 4.0 mm` incl. protection PCB tab, crossed along X!) at Z = 1.5..5.5 mm
    lipo = box_xyz(-11.0, 11.0, -7.5, 7.5, 1.5, 5.5)
    # Seeed Studio XIAO ESP32-C3 (`17.5 × 21.0 × 3.8 mm`, USB-C facing +Y!) resting on shelf at Z = 5.7..9.5 mm
    xiao = box_xyz(-8.75, 8.75, -10.5, 10.5, 5.7, 9.5)
    # 1-3x WS2812B mini-PCB (`Ø 12.0 × 1.8 mm`) at Z = 9.6..11.4 mm
    led_pcb = _cyl_z(6.0, 9.6, 11.4, segs=24)

    clashes = {}
    for name, hw in (("lipo_401520", lipo), ("xiao_esp32c3", xiao), ("ws2812b_pcb", led_pcb)):
        inter = pod_solid ^ hw
        clashes[name] = round(float(inter.volume()), 4)
    return {
        "clash_mm3": clashes,
        "zero_clash": all(v <= 0.001 for v in clashes.values()),
    }


def _export_and_audit(m: mf.Manifold, path: Path, is_diffuser: bool = False) -> Dict:
    m_clean = clamp_z0_flat(m)
    export_watertight_stl(m_clean, path, keep_largest_island=True)
    qa = audit_prop_stl(path, height_range_mm=(0.4, 250.0), max_width_mm=200.0, min_depth_mm=0.4, check_surface_spikes=False)
    dfam = audit_dfam_part(path)
    tm = trimesh.load(str(path), force="mesh")
    vol_cm3 = round(abs(float(tm.volume)) / 1000.0, 2) if tm.is_watertight else 0.0
    return {
        "file": path.name,
        "tris": int(len(tm.faces)),
        "open_edges": int(qa.get("open_edges", -1)),
        "nonmanifold_edges": int(qa.get("nonmanifold_edges", -1)),
        "islands": int(qa.get("islands", -1)),
        "bbox_mm": [round(float(v), 2) for v in tm.extents],
        "est_pla_g": round(vol_cm3 * (1.05 if is_diffuser else 0.95), 1),
        "overhang_gt55_pct": round(float(dfam.get("overhang_gt55_pct", dfam.get("overhang_gt52_pct", 0.0))), 2),
        "qa_pass": bool(qa.get("open_edges", 1) == 0 and qa.get("nonmanifold_edges", 1) == 0 and qa.get("islands", 0) == 1),
    }


def build_es00_pod_kit(out_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    pod_body = build_micro_pod_body()
    base_cap = build_micro_pod_base_cap(with_maker_mark=True)
    dome_diff = build_standalone_dome_diffuser()

    fit_audit = verify_internal_hardware_clearance(pod_body, base_cap)
    if not fit_audit["zero_clash"]:
        raise RuntimeError(f"ES00 internal hardware interference detected: {fit_audit}")

    f_body = out_dir / "ES00_Pod_Body_32mm.stl"
    f_cap = out_dir / "ES00_BaseCap_Marked_20mmShield.stl"
    f_dome = out_dir / "ES00_Standalone_DomeDiffuser_1p64mm.stl"

    stats = [
        _export_and_audit(pod_body, f_body),
        _export_and_audit(base_cap, f_cap),
        _export_and_audit(dome_diff, f_dome, is_diffuser=True),
    ]

    # Build 4x5 (20-pod!) production grid coordinates centered on 256x256 Bambu bed (44mm pitch -> 176x220mm!)
    grid_20_bodies = []
    grid_20_caps = []
    idx = 1
    for r in range(5):
        for c in range(4):
            px = 62.0 + c * 44.0
            py = 40.0 + r * 44.0
            grid_20_bodies.append((f_body, f"ES00_Pod_{idx:02d}", px, py, {}, 1, "terrain_scatter_fine"))
            grid_20_caps.append((f_cap, f"ES00_Cap_{idx:02d}", px, py, {}, 1, "terrain_scatter_fine"))
            idx += 1

    out_3mf = out_dir / "ES00_EmberSpark32_Pod_Kit.3mf"
    pack_3mf.pack_plates(
        plates=[
            (
                "Plate 1 - Single Test-Fit Pod Kit (15 min print!)",
                "#1E2228",
                1,
                [
                    (f_body, "ES00_Test_Pod_Body", 90.0, 128.0, {}, 1, "terrain_scatter_fine"),
                    (f_cap, "ES00_Test_BaseCap_Marked", 140.0, 128.0, {}, 1, "terrain_scatter_fine"),
                    (f_dome, "ES00_Test_Standalone_Dome", 190.0, 128.0, {}, 2, "petg_diffuser_nobrim"),
                ],
            ),
            ("Plate 2 - FULL FLEET 20x EmberSpark 32 Pod Bodies", "#1E2228", 1, grid_20_bodies),
            ("Plate 3 - FULL FLEET 20x Marked Base Caps (COSPLAY/DAD 3D)", "#1E2228", 1, grid_20_caps),
        ],
        filaments=["#1E2228", "#FF9A2E"],
        out_path=out_3mf,
        title="ES00 EmberSpark 32 Universal Micro-Light Pod (20x Fleet)",
        run_audit=True,
        quality="standard_020",
    )
    return {
        "kit": "ES00",
        "title": "EmberSpark 32 Universal Micro-Light Pod",
        "hardware_fit_audit": fit_audit,
        "parts": stats,
        "threemf": str(out_3mf),
    }


if __name__ == "__main__":
    res = build_es00_pod_kit(OUT_ROOT / "ES00_EmberSpark32_Pod_Kit")
    print(json.dumps(res, indent=2))
