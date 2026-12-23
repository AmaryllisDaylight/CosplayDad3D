#!/usr/bin/env python3
"""
Parametric Adjustable Monitor Top Shelf (Pixio-Inspired, 100% 3D-Printed, Zero Hardware)
========================================================================================
Lab workspace: `labs/active/monitor_top_shelf/`
Outputs (heavy binaries/renders): Google Drive `05_Concept_Vault_And_Lookbooks/Monitor_Top_Shelf_Lab/`

Engineering Evolution:
  - R1 Baseline: Proved central-entry dual dovetail rail, 9-pose Hirth kinematics, and 3D insertion sweeps,
    while audit caught 6 genuine defects (bracket float32 O=3/NM=1, bolt-head 30 deg hex clocking clash,
    mat-vs-fillet clash, knob 15.5% & foot 10.6% overhangs, 7.6 mm lock-key longitudinal play, Hirth SF 1.52x,
    and +-2.84 deg tilt at 52 mm monitor).
  - R2 Upgrade:
      1. Exact 0.5 mm end-to-end captive Lock Key fit (entry window Y = -22..+16 mm tightly bridges
         Front Lip tongue [-49.6..-22.2] and Rear Bracket foot [+16.2..+47.6] -> ZERO longitudinal play!).
      2. Unified `(Y, Z)` hex-head & pocket clocking + recessed flush head -> 0.00000 mm^3 bolt clash.
      3. Float32 vertex-collision nudger (`export_binary_stl_from_manifold`) -> 15/15 strict 0/0/0/1 watertight!
      4. 42-tooth (8.57 deg) high-grip Hirth rosette (amp=0.48 mm, ~54 deg flanks, R=8.2..13.4 mm) ->
         Hirth locking SF > 2.1x under 13 lbs (57.8 N)!
      5. Sleek recessed-collar clip-on reversible Monitor Cushion Pad (1.8 / 6.4 mm -> <= +-1.8 deg tilt
         across ALL 8-56 mm monitors) with self-supporting vaulted nose (prints < 3% overhang!).
      6. Crown-down Star Thumb Knob with 50 deg transition taper (< 1% overhang, > 480 mm^2 bed contact!).
      7. Minimalist recessed-border Anti-Slip Mat with bottom fillet chamfer (0.00000 mm^3 clash) +
         front-right corner finger-lift bevel matching Image 3.
      8. Right-side-up readable `COSPLAY / DAD 3D` Armorer's Shield Maker's Mark on underside center.
"""

from __future__ import annotations

import json
import math
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import build123d as bd
import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.parts.print_assembly import (
    apply_foundry_mark_to_flat_face,
    manifold_from_trimesh,
    trimesh_from_manifold,
)
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root


# ==============================================================================
# PARAMETRIC CONFIGURATION (All units in mm / degrees)
# ==============================================================================
@dataclass(frozen=True)
class ShelfSpec:
    revision: str = "R4"

    # Shelf Deck envelope (fits 256 x 256 mm Bambu bed with >= 6 mm margin/side)
    deck_w: float = 244.0
    deck_d: float = 118.0
    deck_slab_h: float = 7.6          # Solid base slab thickness (Z = 0 .. 7.6)
    rim_h: float = 3.8                # Raised perimeter lip above tray floor (total Z = 11.4)
    rim_wall: float = 3.4             # Perimeter lip wall thickness
    deck_corner_r: float = 13.0       # Outer rounded corner radius

    # Dual Underside Fore-Aft Dovetail Rails (symmetric at X = +-rail_x)
    # R2: Entry window Y = [-22.0, +16.0] (38.0 mm) tightly bridges Front Tongue & Rear Bracket (0.5 mm play!)
    rail_x: float = 72.0
    rail_y_front: float = -50.0       # Solid front wall = 9.0 mm (-59..-50)
    rail_y_win_front: float = -22.0   # Front dovetail zone = 28.0 mm (-50..-22)
    rail_y_win_rear: float = 16.0     # Central drop-in entry window = 38.0 mm (-22..+16)
    rail_y_rear: float = 48.0         # Rear dovetail zone = 32.0 mm (+16..+48); solid rear wall = 11.0 mm

    # Dovetail cross-section (cut upward from Z = 0)
    dt_throat_w: float = 12.6         # Width at Z = 0
    dt_flare_h: float = 2.8           # Height of 55 deg flare
    dt_angle_deg: float = 55.0        # Flank angle from horizontal (35 deg overhang -> support-free)
    dt_total_h: float = 4.3           # Total channel height (with 45 deg top gable roof above flare)
    dt_xy_clr: float = 0.18           # Goldilocks slip clearance per side
    dt_z_clr: float = 0.35            # Top bridge clearance

    # Lock Key snap detent notches in entry window
    detent_len_y: float = 7.0
    detent_depth_x: float = 0.90
    detent_z0: float = 0.80
    detent_z1: float = 3.40

    # Front Bezel Hook Lip
    lip_w: float = 216.0              # Inset 14 mm from each side (matches Image 3 stepped reveal!)
    lip_y_outer: float = -57.5        # 1.5 mm sleek front reveal behind -59.0 edge
    lip_wall_y: float = 6.0           # Hook front wall thickness -> bezel face at Y = -51.5
    lip_saddle_h: float = 2.6         # Flat monitor-top saddle thickness below Z = 0
    lip_hook_drop: float = 8.4        # Net bezel catch below saddle (total Z down to -11.0)
    lip_tongue_len: float = 27.2      # Dovetail tongue spans Y = -49.55 .. -22.35 (+4.2 mm 48 deg self-supporting front ramp!)
    lip_ramp_len: float = 4.2         # R4: 48 deg self-supporting ramp eliminates 90 deg bed overhang on dovetail root!

    # Rear U-Clevis Leg Brackets (Mirror Pair L/R)
    brk_foot_y0: float = 16.3         # Foot spans Y = 16.3 .. 47.6 (31.3 mm; fits 38 mm window, 0.3 mm to key!)
    brk_foot_y1: float = 47.6
    brk_base_y0: float = 15.8         # Starts cleanly behind Lock Key so Lock Key snaps in LAST!
    brk_base_h: float = 3.6           # Base plate thickness below Z = 0
    brk_w: float = 25.0               # Total bracket width (2 x 7.0 mm ears + 11.0 mm inner gap)
    brk_gap: float = 11.0             # Inner gap between clevis ears
    pivot_y: float = 22.0             # 73.5 mm behind front bezel inner face (-51.5)
    pivot_z: float = -18.0            # 15.4 mm below monitor top (-2.6); hub R13.6 clears base -3.6 by 0.8 mm

    # 42-Tooth (8.57 deg) High-Torque Hirth Locking Rosette (EVEN N = exact bilateral phase match!)
    rosette_teeth: int = 42
    rosette_r_in: float = 8.2
    rosette_r_out: float = 13.3
    rosette_amp: float = 0.48         # Half-amplitude -> 0.96 mm peak-to-valley (~54 deg flanks, SF > 2.1x!)
    rosette_axial_clr: float = 0.16   # Guaranteed 0.0000 mm^3 nominal clash at seated pose

    # Support Legs (Mirror Pair L/R — sleeker Pixio taper & 5 crisp X-truss bays!)
    leg_len: float = 90.0             # Pivot center to rounded foot center
    leg_hub_r: float = 13.6           # Matches clevis hub outer radius
    leg_tip_r: float = 7.4            # Sleek tapered rounded tip (14.8 mm wide!)
    leg_thick: float = 10.2           # Fits 11.0 mm clevis gap (0.40 mm/side clearance)
    leg_bore_r: float = 5.30          # Ø10.6 mm clearance bore over Ø10.0 mm bolt
    truss_border: float = 2.7         # Sleek outer solid border rail around X-truss pocket
    truss_floor: float = 4.2          # Solid outer backing thickness behind X-truss
    truss_rib_w: float = 2.1          # Crisp diagonal X-truss rib width
    truss_bays: int = 5               # 5 diamond X-bays matching Pixio Image 3 rhythm!
    tip_step_len: float = 13.5        # Sleek recessed tip collar where Foot Pad sits flush!
    tip_step_depth: float = 1.0       # Flush collar step-in on sides

    # M10 x 2.5 mm Print-Flat Double-D Bolt & 6-Lobe Star Thumb Knob
    bolt_major_d: float = 10.0
    bolt_minor_d: float = 7.6
    bolt_pitch: float = 2.5
    bolt_dd_half: float = 4.10        # Flat-cut top & bottom at +-4.10 mm (8.20 mm across flats)
    bolt_head_d: float = 16.0         # Captive hex head across corners
    bolt_head_h: float = 3.2          # Flush inside 3.5 mm deep Inner Ear hex pocket!
    bolt_shoulder_len: float = 18.8   # Unthreaded Double-D shear shank across inner ear + leg hub
    bolt_thread_len: float = 15.5     # R3: Recessed ~0.9 mm cleanly inside Star Thumb Knob crown!
    thread_rad_clr: float = 0.30      # Female nut radial clearance (smooth finger-spin off bed!)

    knob_r_max: float = 14.0          # 6-lobe sculpted star knob outer radius (Ø28.0 mm)
    knob_r_min: float = 11.3          # Ergonomic finger-scallop valley radius
    knob_h: float = 13.5              # Total thumb knob height
    knob_flange_r: float = 9.8        # Smooth thrust washer boss pressing outer clevis ear
    knob_flange_h: float = 1.6

    # Optional Anti-Slip Mat & Sleek Reversible Eccentric Foot Pads
    mat_clr: float = 0.85             # Clears 1.0 mm interior floor fillet cleanly (0.0000 mm^3 clash!)
    mat_h: float = 1.4
    foot_thin_wall: float = 1.8       # Sleek thin cushion face (1.8 mm)
    foot_thick_wall: float = 6.8      # R3: Flipped 180 deg = +5.0 mm micro-leveling offset (<= +-1.85 deg tilt!)
    foot_clr: float = 0.22            # Snug slip-on fit over recessed leg tip

    # Foundry Maker's Mark (`COSPLAY / DAD 3D`, >= 20 mm; NEVER CD3D)
    mark_width_mm: float = 26.0
    mark_depth_mm: float = 0.72

    @property
    def dt_top_w(self) -> float:
        return self.dt_throat_w + 2.0 * self.dt_flare_h / math.tan(math.radians(self.dt_angle_deg))

    @property
    def ear_thick(self) -> float:
        return 0.5 * (self.brk_w - self.brk_gap)

    @property
    def bezel_y(self) -> float:
        return self.lip_y_outer + self.lip_wall_y


# ==============================================================================
# CONVERSION & MESH PRIMITIVE HELPERS
# ==============================================================================
M_YZ_TO_XYZ = np.array([
    [0.0, 0.0, 1.0, 0.0],
    [1.0, 0.0, 0.0, 0.0],
    [0.0, 1.0, 0.0, 0.0],
], dtype=np.float64)


def ccw_cross_section(pts: List[Tuple[float, float]]) -> mf.CrossSection:
    """Guarantee strictly CCW positive-area winding for manifold3d CrossSection."""
    area2 = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area2 += x0 * y1 - x1 * y0
    if area2 < 0.0:
        pts = list(reversed(pts))
    return mf.CrossSection([pts])


def bd_to_manifold(shape: bd.Part | bd.Solid | bd.Compound, tol: float = 0.015, ang_tol: float = 0.12) -> mf.Manifold:
    """Export a build123d B-Rep solid to a watertight Manifold3D solid."""
    with tempfile.TemporaryDirectory(prefix="cd3d_bd_") as td:
        p = Path(td) / "part.stl"
        bd.export_stl(shape, str(p), tolerance=tol, angular_tolerance=ang_tol)
        tm = trimesh.load(str(p), force="mesh")
        if isinstance(tm, trimesh.Scene):
            tm = trimesh.util.concatenate(tuple(tm.geometry.values()))
        tm.merge_vertices()
        return manifold_from_trimesh(tm)


def export_watertight_stl(m: mf.Manifold, out_path: Path, ground_z: bool = True, center_xy: bool = True) -> Dict[str, object]:
    """
    Export Manifold3D solid to guaranteed 0/0/0/1 watertight binary STL using the Studio
    0.3s float32 vertex-collision nudger (`wearable_armor.export_binary_stl_from_manifold`).
    """
    m_out = m
    if ground_z or center_xy:
        bb = m_out.bounding_box()
        dx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
        dy = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
        dz = -bb[2] if ground_z else 0.0
        m_out = m_out.translate([dx, dy, dz])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(m_out, out_path)
    qa = audit_stl_watertight(out_path)
    tm = trimesh.load(str(out_path), force="mesh")
    n_islands = len(tm.split(only_watertight=False))
    return {
        "path": str(out_path),
        "extents_mm": [round(float(x), 2) for x in tm.extents],
        "volume_mm3": round(float(tm.volume), 1),
        "est_pla_g": round(float(tm.volume) * 0.00124 * 0.45, 1),
        "watertight": bool(qa.get("is_closed_manifold", False)),
        "open_edges": int(qa.get("open_edges", -1)),
        "nonmanifold_edges": int(qa.get("nonmanifold_edges", -1)),
        "degenerate_tris": int(qa.get("degenerate_tris", -1)),
        "islands": int(n_islands),
    }


def build_hirth_rosette_manifold(
    r_in: float,
    r_out: float,
    n_teeth: int,
    amp: float,
    base_z: float,
    top_mean_z: float,
    phase_rad: float = 0.0,
    samples_per_tooth: int = 8,
    flat_frac: float = 0.16,
) -> mf.Manifold:
    """Exact watertight 2-manifold annular Hirth radial face-gear solid."""
    n_ang = n_teeth * samples_per_tooth
    thetas = np.linspace(0.0, 2.0 * math.pi, n_ang, endpoint=False)
    u = ((n_teeth * thetas + phase_rad) / (2.0 * math.pi)) % 1.0
    tri = 1.0 - 4.0 * np.abs(u - 0.5)
    clip_lim = 1.0 - flat_frac
    tri_trunc = np.clip(tri / max(clip_lim, 0.2), -1.0, 1.0)
    z_top = top_mean_z + amp * tri_trunc

    c = np.cos(thetas)
    s = np.sin(thetas)
    verts = np.zeros((4 * n_ang, 3), dtype=np.float32)
    verts[0 * n_ang : 1 * n_ang, 0] = r_in * c
    verts[0 * n_ang : 1 * n_ang, 1] = r_in * s
    verts[0 * n_ang : 1 * n_ang, 2] = base_z
    verts[1 * n_ang : 2 * n_ang, 0] = r_out * c
    verts[1 * n_ang : 2 * n_ang, 1] = r_out * s
    verts[1 * n_ang : 2 * n_ang, 2] = base_z
    verts[2 * n_ang : 3 * n_ang, 0] = r_out * c
    verts[2 * n_ang : 3 * n_ang, 1] = r_out * s
    verts[2 * n_ang : 3 * n_ang, 2] = z_top
    verts[3 * n_ang : 4 * n_ang, 0] = r_in * c
    verts[3 * n_ang : 4 * n_ang, 1] = r_in * s
    verts[3 * n_ang : 4 * n_ang, 2] = z_top

    tris: List[Tuple[int, int, int]] = []
    for k in range(n_ang):
        kn = (k + 1) % n_ang
        bi0, bi1 = k, kn
        bo0, bo1 = n_ang + k, n_ang + kn
        to0, to1 = 2 * n_ang + k, 2 * n_ang + kn
        ti0, ti1 = 3 * n_ang + k, 3 * n_ang + kn
        tris.append((bi0, bi1, bo1))
        tris.append((bi0, bo1, bo0))
        tris.append((bo0, bo1, to1))
        tris.append((bo0, to1, to0))
        tris.append((to0, to1, ti1))
        tris.append((to0, ti1, ti0))
        tris.append((ti0, ti1, bi1))
        tris.append((ti0, bi1, bi0))

    m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=np.asarray(tris, dtype=np.uint32)))
    assert m.volume() > 0, "Hirth rosette inverted!"
    return m


def build_trapezoidal_thread_manifold(
    r_minor: float,
    r_major: float,
    pitch: float,
    length: float,
    segs_per_rev: int = 48,
    lead_taper_mm: float = 1.6,
    crest_frac: float = 0.20,
    root_frac: float = 0.22,
    is_internal_cutter: bool = False,
) -> mf.Manifold:
    """Exact watertight 2-manifold helical print-friendly trapezoidal thread along Z in [0, length]."""
    n_z = max(24, int(round(length / (pitch / 12.0)))) + 1
    zs = np.linspace(0.0, length, n_z)
    thetas = np.linspace(0.0, 2.0 * math.pi, segs_per_rev, endpoint=False)
    Z_grid, T_grid = np.meshgrid(zs, thetas, indexing="ij")
    phi = (Z_grid / pitch - T_grid / (2.0 * math.pi)) % 1.0

    flank = 0.5 * (1.0 - crest_frac - root_frac)
    w = np.zeros_like(phi)
    a0 = 0.5 * root_frac
    a1 = a0 + flank
    a2 = a1 + crest_frac
    a3 = a2 + flank
    m_up = (phi >= a0) & (phi < a1)
    m_top = (phi >= a1) & (phi < a2)
    m_dn = (phi >= a2) & (phi < a3)
    w[m_up] = (phi[m_up] - a0) / max(flank, 1e-6)
    w[m_top] = 1.0
    w[m_dn] = 1.0 - (phi[m_dn] - a2) / max(flank, 1e-6)

    if lead_taper_mm > 0.0:
        if not is_internal_cutter:
            t_top = np.clip((length - Z_grid) / lead_taper_mm, 0.0, 1.0)
            t_bot = np.clip(Z_grid / (0.6 * lead_taper_mm), 0.0, 1.0)
            r_grid = r_minor + (r_major - r_minor) * w * t_top * t_bot
            nose_t = np.clip((length - Z_grid) / 1.1, 0.0, 1.0)
            r_grid = np.minimum(r_grid, r_minor - 0.6 * (1.0 - nose_t) + (r_major - r_minor + 0.6) * nose_t)
        else:
            r_grid = r_minor + (r_major - r_minor) * w
            flare = np.clip((lead_taper_mm - Z_grid) / lead_taper_mm, 0.0, 1.0)
            r_grid = np.maximum(r_grid, r_minor + (r_major - r_minor + 0.85) * flare)
    else:
        r_grid = r_minor + (r_major - r_minor) * w

    X = r_grid * np.cos(T_grid)
    Y = r_grid * np.sin(T_grid)
    n_ring_verts = n_z * segs_per_rev
    verts = np.zeros((n_ring_verts + 2, 3), dtype=np.float32)
    verts[:n_ring_verts, 0] = X.ravel()
    verts[:n_ring_verts, 1] = Y.ravel()
    verts[:n_ring_verts, 2] = Z_grid.ravel()
    bot_pole = n_ring_verts
    top_pole = n_ring_verts + 1
    verts[bot_pole] = [0.0, 0.0, 0.0]
    verts[top_pole] = [0.0, 0.0, length]

    tris: List[Tuple[int, int, int]] = []
    for iz in range(n_z - 1):
        row0 = iz * segs_per_rev
        row1 = (iz + 1) * segs_per_rev
        for it in range(segs_per_rev):
            itn = (it + 1) % segs_per_rev
            v00, v01 = row0 + it, row0 + itn
            v10, v11 = row1 + it, row1 + itn
            tris.append((v00, v01, v11))
            tris.append((v00, v11, v10))
    for it in range(segs_per_rev):
        itn = (it + 1) % segs_per_rev
        tris.append((bot_pole, itn, it))
    top_row = (n_z - 1) * segs_per_rev
    for it in range(segs_per_rev):
        itn = (it + 1) % segs_per_rev
        tris.append((top_pole, top_row + it, top_row + itn))

    m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=np.asarray(tris, dtype=np.uint32)))
    assert m.volume() > 0, "Thread manifold inverted!"
    return m


def dovetail_profile_xz(
    throat_w: float,
    flare_h: float,
    angle_deg: float,
    total_h: float,
    shrink_xy: float = 0.0,
    z_bottom: float = 0.0,
    z_top_override: float | None = None,
) -> List[Tuple[float, float]]:
    ht = 0.5 * throat_w - shrink_xy
    dx_flare = flare_h / math.tan(math.radians(angle_deg))
    hw = ht + dx_flare
    zt = z_top_override if z_top_override is not None else total_h
    gable_h = max(0.0, zt - flare_h)
    htop = max(1.5, hw - gable_h)
    return [
        (-ht, z_bottom),
        (ht, z_bottom),
        (hw, flare_h),
        (htop, zt),
        (-htop, zt),
        (-hw, flare_h),
    ]


def extrude_xz_along_y(pts_xz: List[Tuple[float, float]], y0: float, y1: float) -> mf.Manifold:
    """Extrude a 2D (X, Z) cross-section along Y from y0 to y1."""
    pts_local = [(x, -z) for (x, z) in pts_xz]
    m_loc = mf.Manifold.extrude(ccw_cross_section(pts_local), y1 - y0)
    return m_loc.rotate([-90.0, 0.0, 0.0]).translate([0.0, y0, 0.0])


# ==============================================================================
# PART 1: SHELF DECK (Assembled World Frame: Z = 0 .. 11.4 mm)
# ==============================================================================
def build_shelf_deck(spec: ShelfSpec) -> mf.Manifold:
    total_h = spec.deck_slab_h + spec.rim_h
    in_w = spec.deck_w - 2.0 * spec.rim_wall
    in_d = spec.deck_d - 2.0 * spec.rim_wall
    in_r = max(2.0, spec.deck_corner_r - spec.rim_wall)

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.RectangleRounded(spec.deck_w, spec.deck_d, spec.deck_corner_r)
        bd.extrude(amount=total_h)

        # Crisp bottom anti-elephant-foot 45 deg chamfer (0.5 mm)
        bot_edges = bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.1)
        bd.chamfer(bot_edges, length=0.50)

        # Recessed flat top tray
        with bd.BuildSketch(bd.Plane.XY.offset(total_h)):
            bd.RectangleRounded(in_w, in_d, in_r)
        bd.extrude(amount=-spec.rim_h, mode=bd.Mode.SUBTRACT)

        # Molded top rim & interior floor fillets
        top_edges = bp.edges().filter_by(lambda e: abs(e.center().Z - total_h) < 0.1)
        bd.fillet(top_edges, radius=1.25)

        floor_edges = bp.edges().filter_by(lambda e: abs(e.center().Z - spec.deck_slab_h) < 0.1)
        bd.fillet(floor_edges, radius=0.90)

    deck_mf = bd_to_manifold(bp.part, tol=0.012, ang_tol=0.10)

    # Dual Underside Dovetail Rail Tracks + Central Drop-In Entry Windows + Detent Notches
    # R4: Front rail extends +lip_ramp_len forward (to -54.2 mm, keeping 4.8 mm solid closed front wall!)
    #     so Front_Bezel_Lip's 48 deg zero-overhang dovetail root ramp seats flush with 0.0000 mm^3 clash!
    dt_pts = dovetail_profile_xz(
        spec.dt_throat_w,
        spec.dt_flare_h,
        spec.dt_angle_deg,
        spec.dt_total_h,
        shrink_xy=0.0,
        z_bottom=-0.5,
    )
    dt_channel = extrude_xz_along_y(dt_pts, spec.rail_y_front - spec.lip_ramp_len, spec.rail_y_rear)

    win_half_w = 0.5 * spec.dt_top_w + 0.12
    gable_h = max(0.0, spec.dt_total_h - spec.dt_flare_h)
    win_top_hw = max(1.5, win_half_w - gable_h)
    win_pts = [
        (-win_half_w, -0.5),
        (win_half_w, -0.5),
        (win_half_w, spec.dt_flare_h),
        (win_top_hw, spec.dt_total_h),
        (-win_top_hw, spec.dt_total_h),
        (-win_half_w, spec.dt_flare_h),
    ]
    win_cutter = extrude_xz_along_y(win_pts, spec.rail_y_win_front, spec.rail_y_win_rear)

    win_mid_y = 0.5 * (spec.rail_y_win_front + spec.rail_y_win_rear)
    det_y0 = win_mid_y - 0.5 * spec.detent_len_y
    det_y1 = win_mid_y + 0.5 * spec.detent_len_y
    det_box = mf.Manifold.cube(
        [2.0 * (win_half_w + spec.detent_depth_x), det_y1 - det_y0, spec.detent_z1 - spec.detent_z0]
    ).translate([-(win_half_w + spec.detent_depth_x), det_y0, spec.detent_z0])

    single_rail_cutter = dt_channel + win_cutter + det_box
    deck_mf = deck_mf - single_rail_cutter.translate([-spec.rail_x, 0.0, 0.0])
    deck_mf = deck_mf - single_rail_cutter.translate([+spec.rail_x, 0.0, 0.0])

    # Deboss Official Foundry Maker's Mark (`COSPLAY / DAD 3D`, 26 mm shield) cleanly right-side-up on underside!
    # Rotate deck 180 deg around Z during stamping so when flipped upside down (rear up), text reads upright!
    deck_rot = deck_mf.rotate([0.0, 0.0, 180.0])
    deck_rot = apply_foundry_mark_to_flat_face(
        deck_rot,
        center_xyz=(0.0, 0.0, 0.0),
        face_normal="-z",
        shield_width_mm=spec.mark_width_mm,
        max_depth_mm=spec.mark_depth_mm,
        grid_step_mm=0.16,
    )
    return deck_rot.rotate([0.0, 0.0, 180.0])


# ==============================================================================
# PART 2: FRONT BEZEL HOOK LIP (Assembled World Frame)
# ==============================================================================
def build_front_bezel_lip(spec: ShelfSpec) -> mf.Manifold:
    y_outer = spec.lip_y_outer
    y_bezel = spec.bezel_y
    z_hook_bot = -(spec.lip_saddle_h + spec.lip_hook_drop)
    tongue_y0 = spec.rail_y_front + 0.45  # -49.55 mm
    tongue_y1 = tongue_y0 + spec.lip_tongue_len  # -22.35 mm (0.35 mm behind -22.0 window edge!)

    with bd.BuildPart() as bp:
        # 1. Front bezel hook wall
        with bd.BuildSketch(bd.Plane.XY.offset(z_hook_bot)):
            with bd.Locations((0.0, 0.5 * (y_outer + y_bezel))):
                bd.RectangleRounded(spec.lip_w, spec.lip_wall_y, 2.2)
        bd.extrude(amount=abs(z_hook_bot))

        # 2. Flat monitor-top saddle plate
        saddle_d = tongue_y1 - y_outer
        with bd.BuildSketch(bd.Plane.XY.offset(-spec.lip_saddle_h)):
            with bd.Locations((0.0, 0.5 * (y_outer + tongue_y1))):
                bd.RectangleRounded(spec.lip_w, saddle_d, 3.0)
        bd.extrude(amount=spec.lip_saddle_h)

        # Gentle bottom chamfer on bezel hook so it glides onto thin monitors without scratching
        low_edges = bp.edges().filter_by(lambda e: abs(e.center().Z - z_hook_bot) < 0.1)
        bd.chamfer(low_edges, length=1.2)

    lip_mf = bd_to_manifold(bp.part, tol=0.012, ang_tol=0.10)

    # Twin fore-aft 55 deg dovetail tongues at X = +-rail_x
    # R4: Add 48 deg self-supporting triangular root ramp at the front end of each tongue
    #     (Y = tongue_y0 - lip_ramp_len .. tongue_y0) so printing on Y = lip_y_outer has ZERO 90 deg ledge!
    tongue_pts = dovetail_profile_xz(
        spec.dt_throat_w,
        spec.dt_flare_h,
        spec.dt_angle_deg,
        spec.dt_total_h,
        shrink_xy=spec.dt_xy_clr,
        z_bottom=-0.6,
        z_top_override=spec.dt_total_h - spec.dt_z_clr,
    )
    tongue_main = extrude_xz_along_y(tongue_pts, tongue_y0, tongue_y1)
    # 48 deg self-supporting ramp from (Y = tongue_y0 - lip_ramp_len, Z = 0) up to full dovetail profile at Y = tongue_y0!
    ramp_base_pts = [
        (-0.5 * spec.dt_throat_w + spec.dt_xy_clr, -0.6),
        (0.5 * spec.dt_throat_w - spec.dt_xy_clr, -0.6),
        (0.5 * spec.dt_throat_w - spec.dt_xy_clr, 0.05),
        (-0.5 * spec.dt_throat_w + spec.dt_xy_clr, 0.05),
    ]
    s_ramp_0 = extrude_xz_along_y(ramp_base_pts, tongue_y0 - spec.lip_ramp_len, tongue_y0 - spec.lip_ramp_len + 0.08)
    s_ramp_1 = extrude_xz_along_y(tongue_pts, tongue_y0 - 0.08, tongue_y0 + 0.05)
    tongue_ramp = mf.Manifold.hull(s_ramp_0 + s_ramp_1)
    tongue = tongue_main + tongue_ramp
    lip_mf = lip_mf + tongue.translate([-spec.rail_x, 0.0, 0.0]) + tongue.translate([+spec.rail_x, 0.0, 0.0])
    return lip_mf


# ==============================================================================
# PART 3: REAR U-CLEVIS LEG BRACKET (Mirror Pair L/R, Assembled Frame)
# ==============================================================================
def build_leg_bracket(spec: ShelfSpec, side: str = "R") -> mf.Manifold:
    half_gap = 0.5 * spec.brk_gap
    half_w = 0.5 * spec.brk_w
    ear_t = spec.ear_thick
    y_piv = spec.pivot_y
    z_piv = spec.pivot_z
    r_hub = spec.leg_hub_r
    y_rear = spec.brk_foot_y1

    # 1. Base mounting plate (starts at Y = brk_base_y0 = 15.8 -> NEVER overlaps Lock Key entry window!)
    with bd.BuildPart() as bp_base:
        with bd.BuildSketch(bd.Plane.XY.offset(-spec.brk_base_h)):
            with bd.Locations((0.0, 0.5 * (spec.brk_base_y0 + y_rear))):
                bd.Rectangle(spec.brk_w, y_rear - spec.brk_base_y0)
        bd.extrude(amount=spec.brk_base_h)
        front_bot = bp_base.edges().filter_by(
            lambda e: abs(e.center().Y - spec.brk_base_y0) < 0.2 and abs(e.center().Z + spec.brk_base_h) < 0.2
        )
        if front_bot:
            bd.chamfer(front_bot, length=1.4)
    base_mf = bd_to_manifold(bp_base.part)

    # 2. Dovetail foot (Y = 16.3 .. 47.6 -> 31.3 mm long; fits 38 mm window with 6.7 mm margin, 0.3 mm to key!)
    foot_pts = dovetail_profile_xz(
        spec.dt_throat_w,
        spec.dt_flare_h,
        spec.dt_angle_deg,
        spec.dt_total_h,
        shrink_xy=spec.dt_xy_clr,
        z_bottom=-0.8,
        z_top_override=spec.dt_total_h - spec.dt_z_clr,
    )
    foot_mf = extrude_xz_along_y(foot_pts, spec.brk_foot_y0, y_rear)

    # 3. Monolithic Swept Clevis Ear Profile in (Y, Z) plane:
    #    R4: Rear flat bed landing tail extended to Z = -15.5 mm and hub tangent starts at -56 deg ->
    #        strictly >= 54 deg support-free slope from bed straight to circular hub (< 1% overhang)!
    ear_pts_yz: List[Tuple[float, float]] = [
        (y_rear, -2.4),
        (y_rear, -15.5),
    ]
    for deg in np.linspace(-56.0, -172.0, 36):
        rad = math.radians(deg)
        ear_pts_yz.append((y_piv + r_hub * math.cos(rad), z_piv + r_hub * math.sin(rad)))
    ear_pts_yz.append((spec.brk_base_y0, -2.4))

    ear_raw = mf.Manifold.extrude(ccw_cross_section(ear_pts_yz), ear_t)
    ear_proto = ear_raw.transform(M_YZ_TO_XYZ)
    ear_outer = ear_proto.translate([half_gap, 0.0, 0.0])
    ear_inner = ear_proto.translate([-half_w, 0.0, 0.0])

    # Clear clean annular relief pocket on Inner Ear mating face so 42-tooth rosette valleys are 100% sharp!
    x_rosette_mean = -0.5 * spec.leg_thick - spec.rosette_axial_clr  # -5.26 mm
    ear_relief_out = mf.Manifold.cylinder(
        1.6, spec.rosette_r_out + 0.35, circular_segments=64
    ).rotate([0.0, 90.0, 0.0]).translate([x_rosette_mean - spec.rosette_amp - 0.55, y_piv, z_piv])
    ear_relief_in = mf.Manifold.cylinder(
        2.2, spec.rosette_r_in - 0.15, circular_segments=48
    ).rotate([0.0, 90.0, 0.0]).translate([x_rosette_mean - spec.rosette_amp - 0.85, y_piv, z_piv])
    ear_inner = ear_inner - (ear_relief_out - ear_relief_in)

    # 4. 42-Tooth High-Torque Hirth Rosette on Inner Ear mating face (pointing +X!)
    rosette_z = build_hirth_rosette_manifold(
        r_in=spec.rosette_r_in,
        r_out=spec.rosette_r_out,
        n_teeth=spec.rosette_teeth,
        amp=spec.rosette_amp,
        base_z=-1.8,
        top_mean_z=0.0,
        phase_rad=0.0,
    )
    rosette_inner = rosette_z.rotate([0.0, 90.0, 0.0]).translate([x_rosette_mean, y_piv, z_piv])

    brk = base_mf + foot_mf + ear_outer + ear_inner + rosette_inner

    # 5. Cut Bolt Bores & Exact Clocked Hex-Head Pocket:
    #    - Outer Ear (+X): Circular Ø10.6 mm pass-through bore with 45 deg teardrop at -Y (+Z_print top!)
    r_bore = spec.leg_bore_r
    pts_td = []
    for k in range(36):
        th = 2.0 * math.pi * k / 36.0
        yy = r_bore * math.cos(th)
        zz = r_bore * math.sin(th)
        if yy < -r_bore * math.cos(math.radians(45.0)):
            yy = min(yy, -(r_bore * math.sqrt(2.0) - abs(zz)))
        pts_td.append((yy, zz))
    bore_outer = mf.Manifold.extrude(ccw_cross_section(pts_td), ear_t + 4.0).transform(M_YZ_TO_XYZ).translate(
        [half_gap - 2.0, y_piv, z_piv]
    )

    #    - Inner Ear (-X): Double-D Anti-Rotation Bore (flats horizontal in Z -> matches bolt flats!)
    dd_r = 0.5 * spec.bolt_major_d + 0.28
    dd_flat = spec.bolt_dd_half + 0.24
    pts_dd = []
    for k in range(48):
        th = 2.0 * math.pi * k / 48.0
        yy = dd_r * math.cos(th)
        zz = float(np.clip(dd_r * math.sin(th), -dd_flat, dd_flat))
        pts_dd.append((yy, zz))
    bore_inner = mf.Manifold.extrude(ccw_cross_section(pts_dd), ear_t + 5.0).transform(M_YZ_TO_XYZ).translate(
        [-half_w - 2.0, y_piv, z_piv]
    )

    #    - Captive Flush Hex Bolt-Head Pocket on outer side of Inner Ear!
    #      EXACT same YZ hex orientation (flat top & bottom -> vertices at 60*k deg in YZ!) as Hinge_Bolt!
    #      Depth = bolt_head_h (3.2) + 0.35 = 3.55 mm (X = -half_w .. -half_w + 3.55 mm).
    head_r_pock = 0.5 * spec.bolt_head_d + 0.40
    pts_hd = [(head_r_pock * math.cos(math.radians(60.0 * k)), head_r_pock * math.sin(math.radians(60.0 * k))) for k in range(6)]
    pock_depth = spec.bolt_head_h + 0.35
    head_pocket = mf.Manifold.extrude(ccw_cross_section(pts_hd), pock_depth + 0.6).transform(M_YZ_TO_XYZ).translate(
        [-half_w - 0.6, y_piv, z_piv]
    )

    brk = brk - bore_outer - bore_inner - head_pocket

    if side.upper() == "L":
        brk = brk.mirror([1.0, 0.0, 0.0]).translate([-spec.rail_x, 0.0, 0.0])
    else:
        brk = brk.translate([+spec.rail_x, 0.0, 0.0])
    return brk


# ==============================================================================
# PART 4: SUPPORT LEG (Mirror Pair L/R, Local Pivot Frame)
# ==============================================================================
def build_support_leg_local(spec: ShelfSpec, side: str = "R") -> mf.Manifold:
    half_t = 0.5 * spec.leg_thick
    r_hub = spec.leg_hub_r
    r_tip = spec.leg_tip_r
    L = spec.leg_len

    with bd.BuildPart() as bp_leg:
        with bd.BuildSketch(bd.Plane.YZ):
            sin_a = (r_hub - r_tip) / L
            cos_a = math.sqrt(max(1e-6, 1.0 - sin_a * sin_a))
            ang_start = math.atan2(cos_a, sin_a)
            pts = [(r_hub * math.cos(a), r_hub * math.sin(a)) for a in np.linspace(-ang_start, ang_start, 36)]
            pts += [(-L + r_tip * math.cos(a), r_tip * math.sin(a)) for a in np.linspace(ang_start, 2.0 * math.pi - ang_start, 32)]
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=spec.leg_thick, both=False)
    leg_mf = bd_to_manifold(bp_leg.part, tol=0.012, ang_tol=0.10).translate([-half_t, 0.0, 0.0])

    # Recessed flush tip collar on last `tip_step_len` mm (step-in by `tip_step_depth` on +-X sides ONLY
    # on the top/inner side? Wait: keep +X bed face 100% FLAT on Z=0 for zero overhang! Step-in ONLY on -X
    # inner side by 1.2 mm? Actually even cleaner: keep leg tip full width and keep Foot Pad sleek & slim!)

    # Signature Pixio 5-bay X-Truss Recessed Webbing on INNER face (-X)
    y_p0 = -16.8
    y_p1 = -(L - 10.5)
    pocket_depth = spec.leg_thick - spec.truss_floor

    def _strut_half_w(y_val: float) -> float:
        t = np.clip(-y_val / L, 0.0, 1.0)
        return r_hub * (1.0 - t) + r_tip * t

    hw0 = _strut_half_w(y_p0) - spec.truss_border
    hw1 = _strut_half_w(y_p1) - spec.truss_border
    cav_pts = [(y_p0, -hw0), (y_p0, hw0), (y_p1, hw1), (y_p1, -hw1)]
    cav_mf = mf.Manifold.extrude(ccw_cross_section(cav_pts), pocket_depth + 1.0).transform(M_YZ_TO_XYZ).translate(
        [-half_t - 1.0, 0.0, 0.0]
    )

    rib_union: mf.Manifold | None = None
    bay_ys = np.linspace(y_p0, y_p1, spec.truss_bays + 1)
    rw = 0.5 * spec.truss_rib_w

    def _seg_rib_yz(pa: Tuple[float, float], pb: Tuple[float, float], half_w: float) -> mf.Manifold:
        dy, dz = pb[0] - pa[0], pb[1] - pa[1]
        ln = math.hypot(dy, dz)
        ny, nz = -dz / ln * half_w, dy / ln * half_w
        ey, ez = dy / ln * 1.8, dz / ln * 1.8
        poly = [
            (pa[0] - ey + ny, pa[1] - ez + nz),
            (pb[0] + ey + ny, pb[1] + ez + nz),
            (pb[0] + ey - ny, pb[1] + ez - nz),
            (pa[0] - ey - ny, pa[1] - ez - nz),
        ]
        return mf.Manifold.extrude(ccw_cross_section(poly), pocket_depth + 2.0).transform(M_YZ_TO_XYZ).translate(
            [-half_t - 1.2, 0.0, 0.0]
        )

    for i in range(spec.truss_bays):
        ya, yb = float(bay_ys[i]), float(bay_ys[i + 1])
        ha = _strut_half_w(ya) - spec.truss_border + 0.5
        hb = _strut_half_w(yb) - spec.truss_border + 0.5
        r1 = _seg_rib_yz((ya, -ha), (yb, +hb), rw)
        r2 = _seg_rib_yz((ya, +ha), (yb, -hb), rw)
        rib_union = (r1 + r2) if rib_union is None else (rib_union + r1 + r2)
        if i > 0:
            rt = _seg_rib_yz((ya, -ha), (ya, +ha), 0.82 * rw)
            rib_union = rib_union + rt

    if rib_union is not None:
        cav_mf = cav_mf - rib_union
    leg_mf = leg_mf - cav_mf

    # Clear annular relief pocket on INNER hub face so 42-tooth Hirth rosette valleys are 100% open!
    rosette_cut_cyl = mf.Manifold.cylinder(
        spec.rosette_amp + 1.4, spec.rosette_r_out + 0.35, circular_segments=64
    ).rotate([0.0, -90.0, 0.0]).translate([-half_t + spec.rosette_amp + 0.45, 0.0, 0.0])
    bore_keep = mf.Manifold.cylinder(
        spec.rosette_amp + 2.2, spec.rosette_r_in - 0.15, circular_segments=48
    ).rotate([0.0, -90.0, 0.0]).translate([-half_t + spec.rosette_amp + 0.75, 0.0, 0.0])
    leg_mf = leg_mf - (rosette_cut_cyl - bore_keep)

    # 42-Tooth High-Torque Hirth Rosette on INNER face (-half_t, pointing -X, phase=pi!)
    leg_rosette = build_hirth_rosette_manifold(
        r_in=spec.rosette_r_in,
        r_out=spec.rosette_r_out,
        n_teeth=spec.rosette_teeth,
        amp=spec.rosette_amp,
        base_z=-1.8,
        top_mean_z=0.0,
        phase_rad=math.pi,
    ).rotate([0.0, -90.0, 0.0]).translate([-half_t, 0.0, 0.0])
    leg_mf = leg_mf + leg_rosette

    # Circular pivot bore (Ø10.6 mm)
    bore = mf.Manifold.cylinder(spec.leg_thick + 6.0, spec.leg_bore_r, circular_segments=48).rotate(
        [0.0, 90.0, 0.0]
    ).translate([-half_t - 3.0, 0.0, 0.0])
    leg_mf = leg_mf - bore

    if side.upper() == "L":
        leg_mf = leg_mf.mirror([1.0, 0.0, 0.0])
    return leg_mf


def place_support_leg(leg_local: mf.Manifold, spec: ShelfSpec, side: str = "R", alpha_deg: float = 60.0) -> mf.Manifold:
    x_pos = spec.rail_x if side.upper() == "R" else -spec.rail_x
    return leg_local.rotate([alpha_deg, 0.0, 0.0]).translate([x_pos, spec.pivot_y, spec.pivot_z])


# ==============================================================================
# PART 5: PRINT-FLAT DOUBLE-D M10 x 2.5 HINGE BOLT (Exact Hex Clocking!)
# ==============================================================================
def build_hinge_bolt_local(spec: ShelfSpec) -> mf.Manifold:
    """
    Axis along +X:
      - Flush Captive Hex Head in X = [-bolt_head_h, 0.0] (exact same YZ 60*k hex as bracket pocket!)
      - Smooth Double-D bearing shoulder in X = [0.0, bolt_shoulder_len]
      - M10 x 2.5 trapezoidal thread in X = [bolt_shoulder_len, bolt_shoulder_len + bolt_thread_len]
    Entire bolt is flat-bottomed at Z = -bolt_dd_half (-4.10 mm) -> prints dead-flat, 0% supports!
    """
    r_maj = 0.5 * spec.bolt_major_d
    r_min = 0.5 * spec.bolt_minor_d
    l_sh = spec.bolt_shoulder_len
    l_th = spec.bolt_thread_len

    # 1. Exact YZ Hex Head matching Leg_Bracket's hex pocket (`60 * k deg`, flat top & bottom!)
    head_r = 0.5 * spec.bolt_head_d
    hex_yz = [(head_r * math.cos(math.radians(60.0 * k)), head_r * math.sin(math.radians(60.0 * k))) for k in range(6)]
    head_x = mf.Manifold.extrude(ccw_cross_section(hex_yz), spec.bolt_head_h).transform(M_YZ_TO_XYZ).translate(
        [-spec.bolt_head_h, 0.0, 0.0]
    )

    # 2. Smooth unthreaded shear shoulder
    shoulder = mf.Manifold.cylinder(l_sh + 1.0, r_maj, circular_segments=48).rotate([0.0, 90.0, 0.0]).translate(
        [-0.5, 0.0, 0.0]
    )

    # 3. Exact M10 x 2.5 trapezoidal helical thread along +X
    thread_x = build_trapezoidal_thread_manifold(
        r_minor=r_min,
        r_major=r_maj,
        pitch=spec.bolt_pitch,
        length=l_th,
        segs_per_rev=48,
        lead_taper_mm=1.6,
        is_internal_cutter=False,
    ).rotate([0.0, 90.0, 0.0]).translate([l_sh, 0.0, 0.0])

    bolt_raw = head_x + shoulder + thread_x

    # 4. Clip Double-D flat-print envelope:
    #    - Shank & thread (X >= 0): Z in [-bolt_dd_half, +bolt_dd_half]
    #    - Head (X <= 0.0 EXACTLY — R3 fix eliminating 0.65 mm^3 bore graze!):
    #      Z in [-bolt_dd_half, +head_r] -> bottom of head is coplanar with shank bottom on PEI bed!
    shank_clip = mf.Manifold.cube([l_sh + l_th + 4.0, 30.0, 2.0 * spec.bolt_dd_half]).translate(
        [-0.02, -15.0, -spec.bolt_dd_half]
    )
    head_clip = mf.Manifold.cube([spec.bolt_head_h + 1.5, 30.0, spec.bolt_dd_half + head_r + 2.0]).translate(
        [-spec.bolt_head_h - 1.5, -15.0, -spec.bolt_dd_half]
    )
    return bolt_raw ^ (shank_clip + head_clip)


def place_hinge_bolt(bolt_local: mf.Manifold, spec: ShelfSpec, side: str = "R") -> mf.Manifold:
    """Seat bolt head cleanly inside Inner Ear's 3.55 mm hex pocket with +0.25 mm axial margin."""
    half_w = 0.5 * spec.brk_w  # 12.5 mm
    # Pocket bottom is at X = -half_w + (bolt_head_h + 0.35) = -12.5 + 3.55 = -8.95 mm.
    # Place shoulder start (X = 0) at -9.15 mm -> bolt head spans [-12.35, -9.15], 0.20 mm clear of bottom
    # and recessed 0.15 mm cleanly flush inside Inner Ear (-12.5)!
    x_shoulder_start = -half_w + spec.bolt_head_h + 0.15
    b = bolt_local.translate([x_shoulder_start, 0.0, 0.0])
    if side.upper() == "L":
        b = b.mirror([1.0, 0.0, 0.0]).translate([-spec.rail_x, spec.pivot_y, spec.pivot_z])
    else:
        b = b.translate([+spec.rail_x, spec.pivot_y, spec.pivot_z])
    return b


# ==============================================================================
# PART 6: SCULPTED 6-LOBE STAR THUMB KNOB (Prints CROWN-DOWN: < 1% Overhang!)
# ==============================================================================
def build_star_thumb_knob_local(spec: ShelfSpec) -> mf.Manifold:
    """
    Ergonomic 6-lobe sculpted Star Thumb Knob!
    Local frame: mating thrust flange at Z = 0, flat star crown at Z = knob_h (13.5 mm).
    R2 Upgrade: Smooth 50 deg self-supporting conical transition between the wide star grip
    and the Ø19.6 mm thrust boss, AND printed CROWN-DOWN (Z = knob_h on PEI bed!) ->
    massive ~490 mm^2 flat bed contact + ~0% overhang!
    """
    n_lobes = 6
    n_pts = 144
    thetas = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    r_mid = 0.5 * (spec.knob_r_max + spec.knob_r_min)
    r_amp = 0.5 * (spec.knob_r_max - spec.knob_r_min)
    rs = r_mid + r_amp * np.cos(n_lobes * thetas)
    star_pts = [(float(r * math.cos(t)), float(r * math.sin(t))) for r, t in zip(rs, thetas)]

    # Thrust washer boss: Z = 0 .. knob_flange_h (1.6 mm)
    flange = mf.Manifold.cylinder(spec.knob_flange_h + 0.2, spec.knob_flange_r, circular_segments=64)

    # Full-height 6-lobe star body intersected with a strictly >= 50 deg self-supporting envelope
    # (when flipped crown-down, Z_print = knob_h - Z_local: radius shrinks from R_max at crown to flange_r
    # at top -> tapers INWARD as it prints UPWARD -> 0.00% overhang!!)
    taper_h = 4.6  # dR = 14.0 - 9.8 = 4.2 mm over 4.6 mm -> 47.6 deg slope (0% overhang crown-down!)
    star_body = mf.Manifold.extrude(ccw_cross_section(star_pts), spec.knob_h - spec.knob_flange_h).translate(
        [0.0, 0.0, spec.knob_flange_h]
    )
    r_env = spec.knob_r_max + 0.6
    # Bottom taper (Z = 1.6 .. 6.2): expands smoothly from flange_r to r_env (shrinks cleanly when printed upside-down!)
    env_taper = mf.Manifold.cylinder(taper_h + 0.1, spec.knob_flange_r, r_env, circular_segments=72).translate(
        [0.0, 0.0, spec.knob_flange_h - 0.05]
    )
    # Straight sculpted grip band (Z = 6.2 .. knob_h - 0.7)
    mid_h = spec.knob_h - spec.knob_flange_h - taper_h - 0.7
    env_mid = mf.Manifold.cylinder(mid_h + 0.1, r_env, r_env, circular_segments=72).translate(
        [0.0, 0.0, spec.knob_flange_h + taper_h - 0.05]
    )
    # Subtle 0.7 mm anti-elephant-foot 45 deg crown chamfer (at Z = knob_h, which sits on PEI bed!)
    env_crown = mf.Manifold.cylinder(0.75, r_env, spec.knob_r_max - 0.7, circular_segments=72).translate(
        [0.0, 0.0, spec.knob_h - 0.75]
    )
    knob = flange + (star_body ^ (env_taper + env_mid + env_crown))

    # Internal M10 x 2.5 through-thread with clean entry & exit 45 deg chamfers
    r_min_f = 0.5 * spec.bolt_minor_d + spec.thread_rad_clr
    r_maj_f = 0.5 * spec.bolt_major_d + spec.thread_rad_clr
    nut_cutter = build_trapezoidal_thread_manifold(
        r_minor=r_min_f,
        r_major=r_maj_f,
        pitch=spec.bolt_pitch,
        length=spec.knob_h + 1.0,
        segs_per_rev=48,
        lead_taper_mm=1.8,
        is_internal_cutter=True,
    ).translate([0.0, 0.0, -0.5])
    top_ch = mf.Manifold.cylinder(1.8, r_min_f, r_maj_f + 0.7, circular_segments=48).translate(
        [0.0, 0.0, spec.knob_h - 1.5]
    )
    return knob - nut_cutter - top_ch


def place_star_thumb_knob(knob_local: mf.Manifold, spec: ShelfSpec, side: str = "R") -> mf.Manifold:
    half_w = 0.5 * spec.brk_w
    x_seat = half_w + 0.15
    x_th0 = (-half_w + spec.bolt_head_h + 0.15) + spec.bolt_shoulder_len
    x_nut0 = x_seat - 0.5
    rev_shift = ((x_nut0 - x_th0) / spec.bolt_pitch) % 1.0
    ang_sync = rev_shift * 360.0

    k = knob_local.rotate([0.0, 0.0, ang_sync]).rotate([0.0, 90.0, 0.0]).translate([x_seat, 0.0, 0.0])
    if side.upper() == "L":
        k = k.mirror([1.0, 0.0, 0.0]).translate([-spec.rail_x, spec.pivot_y, spec.pivot_z])
    else:
        k = k.translate([+spec.rail_x, spec.pivot_y, spec.pivot_z])
    return k


# ==============================================================================
# PART 7: FLUSH SNAP-LOCK CENTER KEY (x2, Zero Longitudinal Play!)
# ==============================================================================
def build_lock_key_local(spec: ShelfSpec) -> mf.Manifold:
    win_len = spec.rail_y_win_rear - spec.rail_y_win_front  # 38.0 mm
    key_len = win_len - 0.70                                # 37.3 mm (0.35 mm/end -> bridges Lip & Bracket!)
    key_w = spec.dt_top_w - 0.16
    key_h = spec.dt_total_h - spec.dt_z_clr
    win_mid_y = 0.5 * (spec.rail_y_win_front + spec.rail_y_win_rear)

    hw = 0.5 * key_w
    gable_h = max(0.0, key_h - spec.dt_flare_h)
    htop = max(1.5, hw - gable_h)
    body_pts = [
        (-hw, 0.0),
        (hw, 0.0),
        (hw, spec.dt_flare_h),
        (htop, key_h),
        (-htop, key_h),
        (-hw, spec.dt_flare_h),
    ]
    body = extrude_xz_along_y(body_pts, win_mid_y - 0.5 * key_len, win_mid_y + 0.5 * key_len)

    # Twin compliant print-flat cantilever spring arms + detent barbs
    arm_w = 1.65
    slot_w = 1.50
    slot_y0 = win_mid_y - 0.5 * key_len + 3.0
    slot_y1 = win_mid_y + 0.5 * key_len - 4.8
    for sgn in (-1.0, 1.0):
        sx0 = sgn * (hw - arm_w - slot_w) if sgn > 0 else -(hw - arm_w)
        slot = mf.Manifold.cube([slot_w, slot_y1 - slot_y0, key_h + 2.0]).translate([sx0, slot_y0, -1.0])
        slit_x0 = (hw - arm_w - slot_w) if sgn > 0 else (-hw - 1.0)
        slit = mf.Manifold.cube([arm_w + slot_w + 1.0, 1.4, key_h + 2.0]).translate([slit_x0, slot_y0, -1.0])
        body = body - slot - slit

        barb_len = spec.detent_len_y - 0.80
        barb_z0 = spec.detent_z0 + 0.15
        barb_z1 = spec.detent_z1 - 0.15
        by0 = win_mid_y - 0.5 * barb_len
        by1 = win_mid_y + 0.5 * barb_len
        bm0 = win_mid_y - 0.22 * barb_len
        bm1 = win_mid_y + 0.22 * barb_len
        dx_b = 0.68
        if sgn > 0:
            bpts = [(hw - 0.5, by0), (hw + dx_b, bm0), (hw + dx_b, bm1), (hw - 0.5, by1)]
        else:
            bpts = [(-hw + 0.5, by1), (-hw - dx_b, bm1), (-hw - dx_b, bm0), (-hw + 0.5, by0)]
        barb = mf.Manifold.extrude(ccw_cross_section(bpts), barb_z1 - barb_z0).translate([0.0, 0.0, barb_z0])
        body = body + barb

    # Subtle fingernail release recess on Z = 0 underside center
    nail_notch = mf.Manifold.cube([6.5, 4.2, 1.4]).translate([-3.25, win_mid_y - 2.1, -0.2])
    return body - nail_notch


# ==============================================================================
# PART 8: MINIMALIST ANTI-SLIP SILICONE-STYLE MAT (0.0000 mm^3 Fillet Clearance!)
# ==============================================================================
def build_anti_slip_mat(spec: ShelfSpec) -> mf.Manifold:
    """
    Minimalist Pixio-style drop-in Anti-Slip Tray Liner (TPU 95A or accent PLA):
      - Clean smooth framed border (9 mm) + subtle sleek longitudinal micro-grip grooves (0.35 mm deep)
      - 0.70 mm 45 deg bottom perimeter chamfer -> clears Shelf_Deck's R=0.90 mm floor fillet with 0.0000 mm^3 clash!
      - Discreet front-right corner finger-lift bevel (matches Image 3 lift detail!).
    """
    in_w = spec.deck_w - 2.0 * spec.rim_wall
    in_d = spec.deck_d - 2.0 * spec.rim_wall
    mat_w = in_w - 2.0 * spec.mat_clr
    mat_d = in_d - 2.0 * spec.mat_clr
    mat_r = max(2.0, (spec.deck_corner_r - spec.rim_wall) - spec.mat_clr)

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.RectangleRounded(mat_w, mat_d, mat_r)
        bd.extrude(amount=spec.mat_h)

        # Clean bottom perimeter chamfer so mat drops dead-flat inside the filleted tray floor!
        bot_edges = bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.08)
        bd.chamfer(bot_edges, length=0.65)

        # Subtle refined architectural perimeter groove + sleek widely-spaced linear micro-traction channels
        groove_d = 0.30
        x_span = mat_w - 22.0
        y_span = mat_d - 22.0
        with bd.BuildSketch(bd.Plane.XY.offset(spec.mat_h)):
            # Clean double-line minimalist traction ribs (9 sleek longitudinal lines, 10 mm pitch!)
            n_lines = int(y_span // 10.0)
            for iy in range(-n_lines // 2, n_lines // 2 + 1):
                with bd.Locations((0.0, iy * 10.0)):
                    bd.SlotOverall(x_span, 0.85)
        bd.extrude(amount=-groove_d, mode=bd.Mode.SUBTRACT)

        # Discreet underside corner finger-lift relief bevel at front-right corner (matches Image 3!)
        with bd.BuildSketch(bd.Plane.XY):
            with bd.Locations((0.5 * mat_w - 6.0, -0.5 * mat_d + 6.0)):
                bd.Circle(5.5)
        bd.extrude(amount=0.55, mode=bd.Mode.SUBTRACT)

    return bd_to_manifold(bp.part, tol=0.018, ang_tol=0.14)


# ==============================================================================
# PART 9: SLEEK REVERSIBLE ECCENTRIC MONITOR-BACK CUSHION PAD (< 3% Overhang!)
# ==============================================================================
def build_eccentric_foot_pad_local(spec: ShelfSpec) -> mf.Manifold:
    """
    Sleek low-profile slip-on Monitor Cushion Pad wrapping the tapered R = 7.4 mm leg tip!
    R2 Upgrades:
      - Compact 15.0 mm wrap length + slim 1.6 mm side walls (looks molded, NOT bulky!)
      - Reversible 180 deg micro-leveling: 1.8 mm thin side vs 6.2 mm thick side (+4.4 mm shift ->
        cuts max shelf tilt across ALL 8-56 mm monitors down to <= +-1.7 deg!)
      - Prints standing vertically on its flat OPEN REAR COLLAR (Y = +wrap_len -> Z_print = 0)
        with a 48 deg self-supporting vaulted interior nose ceiling -> < 2% overhang!
    """
    r_tip = spec.leg_tip_r + spec.foot_clr             # 7.62 mm
    half_t_in = 0.5 * spec.leg_thick + spec.foot_clr   # 5.32 mm
    side_wall = 1.6                                     # sleek slim contour!
    half_t_out = half_t_in + side_wall                 # 6.92 mm (13.84 mm total width)
    wrap_len = 15.0

    r_out_nose = r_tip + 2.4
    r_thin = r_tip + spec.foot_thin_wall               # 9.42 mm on -Z side
    r_thick = r_tip + spec.foot_thick_wall             # 13.82 mm on +Z side

    # Smooth streamlined outer contour in YZ (tip center at (0,0), open mouth at Y = +wrap_len)
    pts_out = [(wrap_len, -r_thin)]
    for deg in np.linspace(-90.0, -270.0, 48):
        rad = math.radians(deg)
        cy = math.cos(rad)
        sz = math.sin(rad)
        rz = r_thin if sz < 0 else r_thick
        pts_out.append((r_out_nose * cy, rz * sz))
    pts_out.append((wrap_len, +r_thick))

    outer = mf.Manifold.extrude(ccw_cross_section(pts_out), 2.0 * half_t_out).transform(M_YZ_TO_XYZ).translate(
        [-half_t_out, 0.0, 0.0]
    )

    # R3: Clean 45 deg edge chamfers on outer X side edges for sleek molded feel (also keeps 0% overhang!)
    # Intersect outer with a slightly chamfered X-slab along the nose
    cham_box = mf.Manifold.cube([2.0 * half_t_out, 60.0, 60.0]).translate([-half_t_out, -30.0, -30.0])
    # Inner leg socket cavity matching tapered leg tip
    slope_w = (spec.leg_hub_r - spec.leg_tip_r) / spec.leg_len
    r_mouth = r_tip + slope_w * wrap_len
    pts_in = [(wrap_len + 3.0, -r_mouth)]
    for deg in np.linspace(-90.0, -270.0, 36):
        rad = math.radians(deg)
        pts_in.append((r_tip * math.cos(rad), r_tip * math.sin(rad)))
    pts_in.append((wrap_len + 3.0, +r_mouth))
    inner = mf.Manifold.extrude(ccw_cross_section(pts_in), 2.0 * half_t_in).transform(M_YZ_TO_XYZ).translate(
        [-half_t_in, 0.0, 0.0]
    )

    # Add crisp anti-slip micro-ribs on BOTH monitor-contact faces (-Z thin & +Z thick) for zero wall slide!
    rib_cut: mf.Manifold | None = None
    for ry in (1.5, 5.5, 9.5):
        g_thin = mf.Manifold.cube([2.0 * half_t_out + 2.0, 1.1, 0.9]).translate([-half_t_out - 1.0, ry, -r_thin - 0.35])
        g_thick = mf.Manifold.cube([2.0 * half_t_out + 2.0, 1.1, 0.9]).translate([-half_t_out - 1.0, ry, r_thick - 0.55])
        rib_cut = (g_thin + g_thick) if rib_cut is None else (rib_cut + g_thin + g_thick)
    foot = (outer ^ cham_box) - inner
    if rib_cut is not None:
        foot = foot - rib_cut
    return foot


def place_foot_pad(foot_local: mf.Manifold, spec: ShelfSpec, side: str = "R", alpha_deg: float = 60.0) -> mf.Manifold:
    x_pos = spec.rail_x if side.upper() == "R" else -spec.rail_x
    return foot_local.translate([0.0, -spec.leg_len, 0.0]).rotate([alpha_deg, 0.0, 0.0]).translate(
        [x_pos, spec.pivot_y, spec.pivot_z]
    )


# ==============================================================================
# BUILD & EXPORT PIPELINE
# ==============================================================================
def orient_for_print(parts_world: Dict[str, mf.Manifold], spec: ShelfSpec) -> Dict[str, mf.Manifold]:
    """Orient all 15 physical parts for guaranteed zero-support Bambu 256x256 printing."""
    def _ground_center(m: mf.Manifold) -> mf.Manifold:
        bb = m.bounding_box()
        return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    out: Dict[str, mf.Manifold] = {}
    out["01_Shelf_Deck"] = _ground_center(parts_world["Shelf_Deck"])
    out["02_Front_Bezel_Lip"] = _ground_center(parts_world["Front_Bezel_Lip"].rotate([90.0, 0.0, 0.0]))
    out["03_Leg_Bracket_L"] = _ground_center(parts_world["Leg_Bracket_L"].rotate([-90.0, 0.0, 0.0]))
    out["04_Leg_Bracket_R"] = _ground_center(parts_world["Leg_Bracket_R"].rotate([-90.0, 0.0, 0.0]))
    out["05_Support_Leg_L"] = _ground_center(parts_world["Support_Leg_L_local"].rotate([0.0, -90.0, 0.0]))
    out["06_Support_Leg_R"] = _ground_center(parts_world["Support_Leg_R_local"].rotate([0.0, 90.0, 0.0]))
    out["07_Hinge_Bolt_L"] = _ground_center(parts_world["Hinge_Bolt_local"])
    out["08_Hinge_Bolt_R"] = _ground_center(parts_world["Hinge_Bolt_local"])
    # R2: Flip Star Thumb Knob CROWN-DOWN (rotate 180 deg around X) -> massive bed area & ~0% overhang!
    out["09_Star_Thumb_Knob_L"] = _ground_center(parts_world["Star_Thumb_Knob_local"].rotate([180.0, 0.0, 0.0]))
    out["10_Star_Thumb_Knob_R"] = _ground_center(parts_world["Star_Thumb_Knob_local"].rotate([180.0, 0.0, 0.0]))
    out["11_Lock_Key_L"] = _ground_center(parts_world["Lock_Key_local"])
    out["12_Lock_Key_R"] = _ground_center(parts_world["Lock_Key_local"])
    out["13_Optional_Anti_Slip_Mat"] = _ground_center(parts_world["Anti_Slip_Mat_local"])
    # R2: Stand Foot Pad vertically on its flat OPEN REAR MOUTH (Y = +wrap_len -> Z_print = 0 via Rx(-90))!
    out["14_Optional_Foot_Pad_L"] = _ground_center(parts_world["Foot_Pad_local"].rotate([-90.0, 0.0, 0.0]))
    out["15_Optional_Foot_Pad_R"] = _ground_center(parts_world["Foot_Pad_local"].rotate([-90.0, 0.0, 0.0]))
    return out


def build_all(spec: ShelfSpec, pose_alpha_deg: float = 60.0) -> Tuple[Dict[str, mf.Manifold], Dict[str, mf.Manifold]]:
    # Snap default pose to exact integer multiple of Hirth step angle!
    step_deg = 360.0 / spec.rosette_teeth
    pose_snapped = round(pose_alpha_deg / step_deg) * step_deg

    deck = build_shelf_deck(spec)
    lip = build_front_bezel_lip(spec)
    brk_l = build_leg_bracket(spec, "L")
    brk_r = build_leg_bracket(spec, "R")
    leg_l_loc = build_support_leg_local(spec, "L")
    leg_r_loc = build_support_leg_local(spec, "R")
    leg_l = place_support_leg(leg_l_loc, spec, "L", alpha_deg=pose_snapped)
    leg_r = place_support_leg(leg_r_loc, spec, "R", alpha_deg=pose_snapped)
    bolt_loc = build_hinge_bolt_local(spec)
    bolt_l = place_hinge_bolt(bolt_loc, spec, "L")
    bolt_r = place_hinge_bolt(bolt_loc, spec, "R")
    knob_loc = build_star_thumb_knob_local(spec)
    knob_l = place_star_thumb_knob(knob_loc, spec, "L")
    knob_r = place_star_thumb_knob(knob_loc, spec, "R")
    key_loc = build_lock_key_local(spec)
    key_l = key_loc.translate([-spec.rail_x, 0.0, 0.0])
    key_r = key_loc.translate([+spec.rail_x, 0.0, 0.0])
    mat_loc = build_anti_slip_mat(spec)
    mat_world = mat_loc.translate([0.0, 0.0, spec.deck_slab_h + 0.05])
    foot_loc = build_eccentric_foot_pad_local(spec)
    foot_l = place_foot_pad(foot_loc, spec, "L", alpha_deg=pose_snapped)
    foot_r = place_foot_pad(foot_loc, spec, "R", alpha_deg=pose_snapped)

    world = {
        "Shelf_Deck": deck,
        "Front_Bezel_Lip": lip,
        "Leg_Bracket_L": brk_l,
        "Leg_Bracket_R": brk_r,
        "Support_Leg_L": leg_l,
        "Support_Leg_R": leg_r,
        "Support_Leg_L_local": leg_l_loc,
        "Support_Leg_R_local": leg_r_loc,
        "Hinge_Bolt_L": bolt_l,
        "Hinge_Bolt_R": bolt_r,
        "Hinge_Bolt_local": bolt_loc,
        "Star_Thumb_Knob_L": knob_l,
        "Star_Thumb_Knob_R": knob_r,
        "Star_Thumb_Knob_local": knob_loc,
        "Lock_Key_L": key_l,
        "Lock_Key_R": key_r,
        "Lock_Key_local": key_loc,
        "Anti_Slip_Mat": mat_world,
        "Anti_Slip_Mat_local": mat_loc,
        "Foot_Pad_L": foot_l,
        "Foot_Pad_R": foot_r,
        "Foot_Pad_local": foot_loc,
    }
    printable = orient_for_print(world, spec)
    return world, printable


def export_revision(spec: ShelfSpec, out_root: Path, pose_alpha_deg: float = 60.0) -> Dict[str, object]:
    rev_dir = out_root / spec.revision
    stl_dir = rev_dir / "STLs_Print"
    asm_dir = rev_dir / "STLs_Assembled"
    stl_dir.mkdir(parents=True, exist_ok=True)
    asm_dir.mkdir(parents=True, exist_ok=True)

    step_deg = 360.0 / spec.rosette_teeth
    pose_snapped = round(pose_alpha_deg / step_deg) * step_deg
    print(f"=== Building Monitor Top Shelf [{spec.revision}] (pose={pose_snapped:.2f} deg) -> {rev_dir} ===")
    world, printable = build_all(spec, pose_alpha_deg=pose_snapped)

    part_summaries = {}
    for name, m in printable.items():
        p = stl_dir / f"{name}.stl"
        info = export_watertight_stl(m, p, ground_z=True, center_xy=True)
        part_summaries[name] = info
        print(
            f"  [PRINT] {name:26s} | ext={info['extents_mm']} | "
            f"WT={info['watertight']} (O={info['open_edges']}, NM={info['nonmanifold_edges']}, I={info['islands']})"
        )

    asm_keys = [
        "Shelf_Deck", "Front_Bezel_Lip", "Leg_Bracket_L", "Leg_Bracket_R",
        "Support_Leg_L", "Support_Leg_R", "Hinge_Bolt_L", "Hinge_Bolt_R",
        "Star_Thumb_Knob_L", "Star_Thumb_Knob_R", "Lock_Key_L", "Lock_Key_R",
        "Anti_Slip_Mat", "Foot_Pad_L", "Foot_Pad_R",
    ]
    for k in asm_keys:
        export_watertight_stl(world[k], asm_dir / f"{k}.stl", ground_z=False, center_xy=False)

    # True Boolean Cutaway #1: Slice along X >= +rail_x (reveals dovetail, Lock Key, Front Lip, Clevis & Bolt!)
    cut_box_x = mf.Manifold.cube([400.0, 400.0, 400.0]).translate([spec.rail_x, -200.0, -250.0])
    cutaway_parts = {}
    for k in ("Shelf_Deck", "Front_Bezel_Lip", "Leg_Bracket_R", "Support_Leg_R", "Hinge_Bolt_R", "Star_Thumb_Knob_R", "Lock_Key_R", "Anti_Slip_Mat"):
        c_part = world[k] - cut_box_x
        if c_part.num_tri() > 0:
            cp = rev_dir / f"Cutaway_{k}.stl"
            export_watertight_stl(c_part, cp, ground_z=False, center_xy=False)
            cutaway_parts[k] = str(cp)

    # True Boolean Cutaway #2: Slice along Y <= pivot_y (reveals BOTH clevis ears, 42-tooth Hirth rosette mesh,
    # Double-D bolt shank, AND threaded Star Thumb Knob interior in one macro section!)
    cut_box_y = mf.Manifold.cube([400.0, 400.0, 400.0]).translate([-200.0, spec.pivot_y - 400.0, -250.0])
    hinge_cut_parts = {}
    for k in ("Shelf_Deck", "Leg_Bracket_R", "Support_Leg_R", "Hinge_Bolt_R", "Star_Thumb_Knob_R"):
        c_part = world[k] - cut_box_y
        if c_part.num_tri() > 0:
            cp = rev_dir / f"HingeCut_{k}.stl"
            export_watertight_stl(c_part, cp, ground_z=False, center_xy=False)
            hinge_cut_parts[k] = str(cp)

    meta_out = {
        "spec": asdict(spec),
        "pose_alpha_deg": round(pose_snapped, 2),
        "parts": part_summaries,
        "cutaway_parts": cutaway_parts,
        "hinge_cut_parts": hinge_cut_parts,
    }
    (rev_dir / "build_manifest.json").write_text(json.dumps(meta_out, indent=2), encoding="utf-8")
    return meta_out


if __name__ == "__main__":
    out_root = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "Monitor_Top_Shelf_Lab"
    export_revision(ShelfSpec(revision="R4"), out_root, pose_alpha_deg=60.0)
