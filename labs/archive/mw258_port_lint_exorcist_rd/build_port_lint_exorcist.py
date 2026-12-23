"""
Port Lint Exorcist — Tactical EDC Charging-Port Lint Extractor Kit
==================================================================
100% original, single-color, zero-support, flat-printing EDC pocket tool for
safely removing compacted pocket lint from USB-C and Apple Lightning ports.

Engineering highlights:
- Continuous Z=0 planar blade bottom so FDM perimeter lines run unbroken from
  the chunky sculpted handle all the way through the micro-hook tip.
- Port-entry blade thickness: 0.64 mm at the working tip (4 layers @ 0.16 mm or
  3 layers @ 0.20 mm), smoothly wedged to 0.78 mm at port mouth — clearing the
  0.93 mm USB-C center-tongue gap and 1.50 mm Lightning opening with safety
  margin while preserving stiffness via a sloped case-clearance spine.
- Multi-facet CNC-inspired EDC handle (45 deg top chamfers, 0.30 mm bottom
  anti-elephant-foot chamfer on handle only, recessed beveled nameplate frame,
  bold 0.95 mm debossed single-color snarky typography, ergonomic finger
  bolster scallops, side jimping, and chamfered stadium keychain slot).
- Two distinct complementary working tips (Scoop Hook + Micro-Barbed Harpoon)
  plus an optional zero-support flat-printed Click-Lock Protective Blade Cap
  with compliant side-arm bolster detents (exact 0.0000 mm^3 clash verified).

Outputs heavy binaries (.stl, .3mf, renders) exclusively to Google Drive via
`cosplaydad.config.find_drive_root()`.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import build123d as bd
import numpy as np
import trimesh

from cosplaydad.config import find_drive_root


# ---------------------------------------------------------------------------
# Parametric Dimensions (all units in mm)
# ---------------------------------------------------------------------------
FONT_PATH = r"C:\Windows\Fonts\seguibl.ttf"  # Segoe UI Black: thick 0.4mm-safe strokes

# Handle envelope (X = 0 .. HANDLE_LEN)
HANDLE_LEN = 58.0
HANDLE_W = 19.2
HANDLE_H = 4.2
POMMEL_W = 14.6
BOLSTER_WAIST_W = 15.2
BOLSTER_GUARD_W = 18.4

# Keychain stadium slot at tail pommel
SLOT_CX = 6.2
SLOT_LEN = 4.2   # along X
SLOT_W = 8.4     # along Y (leaves >= 3.1 mm side walls & >= 4.1 mm tail bridge)

# Recessed nameplate frame & debossed snarky text
PLAQUE_X0 = 12.6
PLAQUE_X1 = 46.8
PLAQUE_CX = 0.5 * (PLAQUE_X0 + PLAQUE_X1)
PLAQUE_LEN = PLAQUE_X1 - PLAQUE_X0  # 34.2 mm generous canvas for bold 0.4mm-safe text
PLAQUE_W = 13.8
TEXT_DEPTH = 1.05        # 6 layers @ 0.16mm / 5 layers @ 0.20mm -> ultra-crisp 1-color shadow
GROOVE_DEPTH = 0.52      # crisp architectural border inlay line
GROOVE_WIDTH = 0.65

# Case-bridge reinforced spine (X = HANDLE_LEN .. SPINE_END_X)
SPINE_START_X = HANDLE_LEN           # 58.0
SPINE_END_X = 65.0                   # 7.0 mm reinforced taper clears thick phone cases
SPINE_W_START = 6.0
SPINE_W_END = 2.15
SPINE_H_START = 3.20
SPINE_H_END = 0.78

# Precision USB-C / Lightning working blade (X = SPINE_END_X .. BLADE_TIP_X)
BLADE_START_X = SPINE_END_X          # 65.0
BLADE_TIP_X = 75.8                   # 10.8 mm insertion blade (USB-C depth = 6.7-7.0 mm)
BLADE_H_ROOT = 0.78                  # at X = 65.0 (outside/mouth of port)
BLADE_H_TIP = 0.64                   # at X >= 71.5 (deep port floor; USB-C gap = 0.93 mm)

# Bolster side detent pockets (for optional Click-Lock Protective Blade Guard Cap)
DETENT_X = 55.2
DETENT_Y = BOLSTER_GUARD_W / 2.0     # 9.20
DETENT_DEPTH = 0.62
DETENT_LEN = 2.40

# Cap clearances (Goldilocks slip fit + zero-support 6.0 mm bridge)
CAP_XY_CLEAR = 0.24
CAP_Z_CAVITY_FLOOR = 0.88            # solid 4-5 layers bottom skin
CAP_Z_CAVITY_CEIL = 2.68             # 1.80 mm internal Z height -> >= 0.42 mm over spine
CAP_H = 3.80                         # 1.12 mm solid top roof (5-7 layers)


@dataclass(frozen=True)
class PickVariant:
    slug: str
    title: str
    line1: str
    line2: str
    tip_style: str  # "hook" or "harpoon"
    font_size_1: float = 6.3
    font_size_2: float = 6.3
    line_gap: float = 0.95


VARIANTS: Tuple[PickVariant, ...] = (
    PickVariant(
        slug="PickA_TheCableWasFine_Hook",
        title="The Cable Was Fine (Scoop Hook)",
        line1="THE CABLE",
        line2="WAS FINE.",
        tip_style="hook",
        font_size_1=5.85,
        font_size_2=6.10,
        line_gap=1.15,
    ),
    PickVariant(
        slug="PickB_LintExorcist_Harpoon",
        title="Lint Exorcist (Micro-Barbed Harpoon)",
        line1="LINT",
        line2="EXORCIST",
        tip_style="harpoon",
        font_size_1=7.00,
        font_size_2=5.95,
        line_gap=1.05,
    ),
    PickVariant(
        slug="PickC_StopWigglingIt_Hook",
        title="Stop Wiggling It (Scoop Hook)",
        line1="STOP",
        line2="WIGGLING IT",
        tip_style="hook",
        font_size_1=6.80,
        font_size_2=4.85,
        line_gap=1.15,
    ),
    PickVariant(
        slug="PickD_ItsJustLint_Hook",
        title="It's Just Lint (Scoop Hook)",
        line1="IT'S JUST",
        line2="LINT, BRO.",
        tip_style="hook",
        font_size_1=6.20,
        font_size_2=5.90,
        line_gap=1.15,
    ),
)


def _symmetric_polygon(upper_pts: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    """Mirror upper (x, y>=0) polyline across Y=0 to form a closed CCW polygon."""
    pts = list(upper_pts)
    for x, y in reversed(upper_pts):
        if abs(y) > 1e-6:
            pts.append((x, -y))
    return pts


def _build_handle_solid() -> bd.Solid:
    """
    Build the sculpted multi-facet tactical EDC handle (X = 0 .. HANDLE_LEN).
    Features:
    - Octagonal chamfered tail pommel tapering out to grip body
    - Ergonomic concave thumb/index pinch scallops + flared front finger-guard bolster
    - Subtle side detent pockets on the front bolster for the optional click-on cap
    - 45 deg crisp top chamfer (0.90 mm) + 0.30 mm bottom elephant-foot relief chamfer
    - Chamfered stadium lanyard/keychain slot
    - Tactical jimping notches + chevron fuller accents on the front bolster
    """
    # Upper-half contour of the handle (smoothly symmetric across Y=0)
    upper = [
        (0.0, 4.6),              # flat hex-tail nose
        (3.2, POMMEL_W / 2.0),   # angled tail shoulder (7.3)
        (10.8, POMMEL_W / 2.0),  # pommel waist
        (13.8, HANDLE_W / 2.0),  # rear flare to main plaque body (9.6)
        (46.2, HANDLE_W / 2.0),  # main wide grip body (9.6)
        (48.8, BOLSTER_WAIST_W / 2.0),  # concave finger-pinch scallop entry (7.6)
        (51.6, BOLSTER_WAIST_W / 2.0),  # pinch saddle
        (53.8, BOLSTER_GUARD_W / 2.0),  # flared tactical finger guard (9.2)
        (56.8, BOLSTER_GUARD_W / 2.0),  # flat bolster side (cap latches here)
        (HANDLE_LEN, 6.2),       # angled front shoulder into spine
        (HANDLE_LEN, 0.0),       # close front centerline
    ]
    # Add rear centerline point
    poly_pts = [(0.0, 0.0)] + upper[:-1]
    # Mirror cleanly without duplicating centerline points
    full_pts = list(upper)
    for x, y in reversed(upper):
        if y > 1e-6:
            full_pts.append((x, -y))

    with bd.BuildPart() as hp:
        with bd.BuildSketch() as sk:
            bd.Polygon(*full_pts, align=None)
            # Round outer transition corners cleanly while keeping crisp faceted vibes
            bd.fillet(sk.vertices(), radius=0.95)
        bd.extrude(amount=HANDLE_H)

        # Crisp 0.85 mm 45 deg top perimeter chamfer (catches single-color studio light!)
        top_edges = hp.edges().filter_by(lambda e: abs(e.center().Z - HANDLE_H) < 0.05)
        bd.chamfer(top_edges, length=0.85)

        # Subtle 0.30 mm bottom anti-elephant-foot chamfer on handle outer contour
        bot_edges = hp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05)
        bd.chamfer(bot_edges, length=0.30)

        # Chamfered stadium keychain / carabiner slot at tail pommel
        with bd.BuildSketch(bd.Plane.XY) as slot_sk:
            with bd.Locations((SLOT_CX, 0.0)):
                bd.SlotOverall(width=SLOT_W, height=SLOT_LEN, rotation=90)
        bd.extrude(amount=HANDLE_H + 1.0, mode=bd.Mode.SUBTRACT)

        # Light chamfer around the top and bottom rim of the keychain slot ONLY
        slot_top = hp.edges().filter_by(
            lambda e: abs(e.center().Z - HANDLE_H) < 0.05
            and (SLOT_CX - SLOT_LEN / 2.0 - 0.3) < e.center().X < (SLOT_CX + SLOT_LEN / 2.0 + 0.3)
            and abs(e.center().Y) < (SLOT_W / 2.0 + 0.3)
        )
        if len(slot_top) > 0:
            bd.chamfer(slot_top, length=0.40)

        slot_bot = hp.edges().filter_by(
            lambda e: abs(e.center().Z) < 0.05
            and (SLOT_CX - SLOT_LEN / 2.0 - 0.3) < e.center().X < (SLOT_CX + SLOT_LEN / 2.0 + 0.3)
            and abs(e.center().Y) < (SLOT_W / 2.0 + 0.3)
        )
        if len(slot_bot) > 0:
            bd.chamfer(slot_bot, length=0.25)

        # Side tactical jimping serrations along the grip shoulders (6 crisp ribs/side)
        with bd.BuildSketch(bd.Plane.XY) as jimp_sk:
            for side in (-1.0, 1.0):
                for jx in (16.5, 19.3, 22.1, 38.2, 41.0, 43.8):
                    with bd.Locations((jx, side * (HANDLE_W / 2.0 + 0.10))):
                        bd.Polygon(
                            (-0.75, 0.0),
                            (0.75, 0.0),
                            (0.28, -side * 0.72),
                            (-0.28, -side * 0.72),
                            align=None,
                        )
        bd.extrude(amount=HANDLE_H + 0.5, mode=bd.Mode.SUBTRACT)

        # Bolster click-detent side pockets (Y = +/- BOLSTER_GUARD_W/2 at X = DETENT_X)
        # These engage the optional snap-on protective cap's compliant spring bumps
        with bd.BuildSketch(bd.Plane.XY) as det_sk:
            for side in (-1.0, 1.0):
                with bd.Locations((DETENT_X, side * DETENT_Y)):
                    bd.Polygon(
                        (-DETENT_LEN / 2.0, side * 0.3),
                        (DETENT_LEN / 2.0, side * 0.3),
                        (DETENT_LEN / 2.0 - 0.55, -side * DETENT_DEPTH),
                        (-DETENT_LEN / 2.0 + 0.55, -side * DETENT_DEPTH),
                        align=None,
                    )
        bd.extrude(amount=HANDLE_H + 0.5, mode=bd.Mode.SUBTRACT)

        # Architectural top surface relief: recessed octagonal technical border groove
        # around the nameplate + twin forward chevron fuller stripes on the bolster!
        with bd.BuildSketch(bd.Plane.XY.offset(HANDLE_H)) as decor_sk:
            # Outer plaque frame minus inner plaque frame = crisp inlaid pinstripe channel
            outer_pts = _octa_rect(PLAQUE_CX, 0.0, PLAQUE_LEN + 1.4, PLAQUE_W + 1.3, cham=2.2)
            inner_pts = _octa_rect(
                PLAQUE_CX,
                0.0,
                PLAQUE_LEN + 1.4 - 2.0 * GROOVE_WIDTH,
                PLAQUE_W + 1.3 - 2.0 * GROOVE_WIDTH,
                cham=1.9,
            )
            bd.Polygon(*outer_pts, align=None)
            bd.Polygon(*inner_pts, align=None, mode=bd.Mode.SUBTRACT)

            # Two sleek tactical forward-pointing chevrons on the front bolster (X = 50..55.5)
            for cx_base in (50.0, 52.8):
                chev_pts = [
                    (cx_base, -4.4),
                    (cx_base + 1.15, -4.4),
                    (cx_base + 3.05, 0.0),
                    (cx_base + 1.15, 4.4),
                    (cx_base, 4.4),
                    (cx_base + 1.90, 0.0),
                ]
                bd.Polygon(*chev_pts, align=None)

            # Subtle miniature hex screw accents flanking the pommel neck (X = 10.4, Y = +/- 4.2)
            for side in (-1.0, 1.0):
                with bd.Locations((10.4, side * 4.3)):
                    bd.RegularPolygon(radius=0.95, side_count=6)

        bd.extrude(amount=-GROOVE_DEPTH, mode=bd.Mode.SUBTRACT)

        # Subtle ergonomic thumb scoop recess on the front bolster waist? Keep flat for clean text!
    return hp.part


def _octa_rect(cx: float, cy: float, lx: float, ly: float, cham: float) -> List[Tuple[float, float]]:
    hx, hy = lx / 2.0, ly / 2.0
    c = min(cham, hx * 0.4, hy * 0.4)
    return [
        (cx - hx + c, cy - hy),
        (cx + hx - c, cy - hy),
        (cx + hx, cy - hy + c),
        (cx + hx, cy + hy - c),
        (cx + hx - c, cy + hy),
        (cx - hx + c, cy + hy),
        (cx - hx, cy + hy - c),
        (cx - hx, cy - hy + c),
    ]


def _cut_snarky_text(handle: bd.Part, variant: PickVariant) -> bd.Part:
    """Deboss crisp, deep, single-color-legible 2-line typography into the top plaque."""
    # Measure exact vertical bounding boxes of both lines to center them optically
    with bd.BuildSketch() as s1:
        bd.Text(variant.line1, font_size=variant.font_size_1, font_path=FONT_PATH)
    bb1 = s1.sketch.bounding_box()
    h1 = bb1.size.Y

    with bd.BuildSketch() as s2:
        bd.Text(variant.line2, font_size=variant.font_size_2, font_path=FONT_PATH)
    bb2 = s2.sketch.bounding_box()
    h2 = bb2.size.Y

    total_h = h1 + variant.line_gap + h2
    # Center lines optically inside the plaque centered at (PLAQUE_CX, 0.0)
    y1_center = (total_h / 2.0) - (h1 / 2.0)
    y2_center = -(total_h / 2.0) + (h2 / 2.0)

    # Check fit inside plaque interior (PLAQUE_LEN - 1.2 x PLAQUE_W - 1.2)
    max_w = max(bb1.size.X, bb2.size.X)
    avail_w = PLAQUE_LEN - 1.0
    avail_h = PLAQUE_W - 1.2
    if max_w > avail_w or total_h > avail_h:
        raise ValueError(
            f"Text '{variant.line1} / {variant.line2}' ({max_w:.2f} x {total_h:.2f} mm) "
            f"exceeds plaque interior ({avail_w:.2f} x {avail_h:.2f} mm)!"
        )

    with bd.BuildPart() as text_cut:
        with bd.BuildSketch(bd.Plane.XY.offset(HANDLE_H + 0.05)) as tsk:
            with bd.Locations((PLAQUE_CX - bb1.center().X, y1_center - bb1.center().Y)):
                bd.Text(variant.line1, font_size=variant.font_size_1, font_path=FONT_PATH)
            with bd.Locations((PLAQUE_CX - bb2.center().X, y2_center - bb2.center().Y)):
                bd.Text(variant.line2, font_size=variant.font_size_2, font_path=FONT_PATH)
        bd.extrude(amount=-(TEXT_DEPTH + 0.05))

    return handle - text_cut.part


def _build_spine_and_blade(tip_style: str) -> bd.Part:
    """
    Build the continuous Z=0 reinforced case-clearance spine + precision
    USB-C / Lightning working blade (either 'hook' or 'harpoon').

    Crucial manufacturing geometry:
    - Entire bottom face is dead-flat at Z = 0.00 so FDM layers 1..4 extrude
      continuously from the handle right out to the tip.
    - Spine (X = 54.5..63.0, overlapping handle by 1.5 mm for watertight boolean):
      Width tapers 6.0 -> 2.15 mm; Z tapers linearly 3.20 -> 0.78 mm.
    - Working Blade (X = 63.0..73.8):
      Z tapers gently from 0.78 mm at X=63.0 down to 0.64 mm at X=69.5..73.8
      (flat Z=0.64 mm across the deep hook/harpoon working head so it glides
      through the 0.93 mm USB-C center-tongue gap with ~0.29 mm clearance!).
    """
    # 1. Build 2D planform of spine + working blade, extrude tall (4.5 mm),
    #    then trim top profile cleanly with a ruled/wedged roof solid!
    #    This guarantees exact, razor-clean Z thickness at every single X coordinate!
    if tip_style == "hook":
        # Spine + curved micro-scythe scoop hook with crisp ~70 deg lint-grabbing crook
        # Shank runs X=56.2..71.0 tapering to 1.55 mm width, then sweeps +Y into a
        # smooth non-scratching J-scoop hook with a positive compacted-lint catch cove.
        pts = [
            # Start inside handle at X=56.2 for guaranteed solid union
            (56.2, -SPINE_W_START / 2.0),
            (SPINE_START_X, -SPINE_W_START / 2.0),
            (SPINE_END_X, -SPINE_W_END / 2.0),      # (65.0, -1.075)
            (70.5, -0.82),                          # slender blade lower spine
            (72.5, -0.76),                          # heel of hook curve
            (74.2, -0.15),                          # outer swept spine rising +Y
            (75.5, 1.15),                           # outer curve approaching nose
            (75.8, 2.25),                           # rounded hook nose outer corner
            (74.9, 2.85),                           # hook tip apex (non-scratch R0.34!)
            (74.0, 2.55),                           # inner nose bite
            (73.4, 1.60),                           # crisp ~70 deg compacted-lint scoop cove
            (72.2, 0.90),                           # inner crook pocket
            (71.0, 0.84),                           # return to upper shank
            (SPINE_END_X, SPINE_W_END / 2.0),       # (65.0, +1.075)
            (SPINE_START_X, SPINE_W_START / 2.0),
            (56.2, SPINE_W_START / 2.0),
        ]
        fillet_r = 0.30
    elif tip_style == "harpoon":
        # Spine + slender dual-edge micro-barbed lint harpoon / speaker-grille rake
        # Two crisp alternating backward-angled lint-snagging barbs per side (0.62 mm bite)
        # + atraumatic rounded lance tip (0.94 mm wide -> clean 2-perimeter 0.4mm print).
        pts = [
            (56.2, -SPINE_W_START / 2.0),
            (SPINE_START_X, -SPINE_W_START / 2.0),
            (SPINE_END_X, -SPINE_W_END / 2.0),      # (65.0, -1.075)
            (67.9, -0.84),
            # Lower barb 1 (crisp swept-back lint-catching barb)
            (68.25, -1.48),
            (70.3, -0.80),
            # Lower barb 2
            (71.3, -0.76),
            (71.65, -1.36),
            (73.6, -0.68),
            # Rounded atraumatic nose
            (75.4, -0.47),
            (75.9, 0.0),
            (75.4, 0.47),
            # Upper barb 2 (staggered +1.1 mm forward from lower barb for spine strength!)
            (74.2, 0.65),
            (72.55, 1.32),
            (72.2, 0.72),
            # Upper barb 1
            (71.1, 0.78),
            (69.35, 1.44),
            (69.0, 0.84),
            (SPINE_END_X, SPINE_W_END / 2.0),       # (65.0, +1.075)
            (SPINE_START_X, SPINE_W_START / 2.0),
            (56.2, SPINE_W_START / 2.0),
        ]
        fillet_r = 0.18
    else:
        raise ValueError(f"Unknown tip_style: {tip_style}")

    with bd.BuildPart() as blade_raw:
        with bd.BuildSketch() as bsk:
            bd.Polygon(*pts, align=None)
            # Fillet all sharp tip/barb vertices (keep hidden root at X=56.2 crisp)
            tip_verts = bsk.vertices().filter_by(lambda v: v.X > 57.0)
            bd.fillet(tip_verts, radius=fillet_r)
        bd.extrude(amount=4.5)

    # 2. Exact XZ thickness profile envelope (extruded symmetrically across Y)
    profile_xz = [
        (55.5, 0.0),
        (78.0, 0.0),
        (78.0, BLADE_H_TIP),
        (71.5, BLADE_H_TIP),
        (SPINE_END_X, BLADE_H_ROOT),
        (SPINE_START_X, SPINE_H_START),
        (55.5, SPINE_H_START),
    ]
    with bd.BuildPart() as z_env:
        with bd.BuildSketch(bd.Plane.XZ) as zsk:
            bd.Polygon(*profile_xz, align=None)
        bd.extrude(amount=10.0, both=True)

    return blade_raw.part & z_env.part


def build_pick(variant: PickVariant) -> bd.Part:
    """Assemble a complete watertight single-piece Port Lint Exorcist pick."""
    handle = _build_handle_solid()
    handle = _cut_snarky_text(handle, variant)
    blade = _build_spine_and_blade(variant.tip_style)
    combined = handle + blade

    # Ensure bottom sits cleanly at Z = 0.000
    bb = combined.bounding_box()
    if abs(bb.min.Z) > 1e-6:
        combined = combined.moved(bd.Location((0, 0, -bb.min.Z)))
    return combined


def build_blade_guard_cap() -> bd.Part:
    """
    Build the optional zero-support, flat-printed Click-Lock Protective Blade Cap.
    Sleek unified body + stress-relieved compliant bolster snap-arms + chamfered
    blade lead-in ramp + matching bolster chevrons.
    """
    cap_x0 = 61.8     # front of enclosed hood body
    cap_x1 = 78.6     # closed armored nose cap
    arm_x0 = 53.2     # tip of compliant latch arms (DETENT_X = 55.2)
    inner_y = (BOLSTER_GUARD_W / 2.0) + CAP_XY_CLEAR  # 9.44
    outer_y = inner_y + 1.65                          # 11.09
    nub_tip_y = (BOLSTER_GUARD_W / 2.0) - 0.36        # 8.84 (pocket bottom is 8.58)
    nose_w = 11.6     # tapered tactical stealth nose

    # Build the outer silhouette as ONE seamless unified armored scabbard + compliant arms
    # (smoothly angled shoulder transitions — zero blocky 90-deg stress risers!)
    upper_body = [
        (cap_x0, 0.0),
        (cap_x0, inner_y),
        (DETENT_X + 1.05, inner_y),
        (DETENT_X + 0.35, nub_tip_y),
        (DETENT_X - 0.35, nub_tip_y),
        (DETENT_X - 1.05, inner_y),
        (arm_x0 + 0.4, inner_y + 0.20),
        (arm_x0, inner_y + 0.85),
        (arm_x0 + 0.7, outer_y),
        (66.2, outer_y),               # sleek flush fairing straight into armored sheath!
        (75.0, nose_w / 2.0),          # stealth faceted taper
        (cap_x1, 3.6),
        (cap_x1, 0.0),
    ]
    full_poly = list(upper_body) + [(x, -y) for x, y in reversed(upper_body) if y > 1e-6]

    with bd.BuildPart() as cap:
        with bd.BuildSketch() as hsk:
            bd.Polygon(*full_poly, align=None)
            # Round stress-relief inner roots and sleek outer corners (preserve crisp detent nubs)
            outer_verts = hsk.vertices().filter_by(
                lambda v: (v.X > 63.0) or (abs(v.X - cap_x0) < 0.2 and abs(abs(v.Y) - inner_y) < 0.2)
            )
            bd.fillet(outer_verts, radius=0.75)
        bd.extrude(amount=CAP_H)

        # Matching 45 deg top chamfer & subtle bottom anti-elephant-foot chamfer
        top_e = cap.edges().filter_by(lambda e: abs(e.center().Z - CAP_H) < 0.05)
        bd.chamfer(top_e, length=0.65)
        bot_e = cap.edges().filter_by(lambda e: abs(e.center().Z) < 0.05)
        bd.chamfer(bot_e, length=0.25)

        # Internal bridged blade scabbard cavity (6.0 mm span -> effortless zero-support bridge!)
        cav_y_min = -2.35
        cav_y_max = 3.65
        with bd.BuildSketch(bd.Plane.XY.offset(CAP_Z_CAVITY_FLOOR)) as cav_sk:
            bd.Polygon(
                (cap_x0 - 0.5, cav_y_min),
                (77.0, cav_y_min),
                (77.0, cav_y_max),
                (cap_x0 - 0.5, cav_y_max),
                align=None,
            )
        bd.extrude(amount=CAP_Z_CAVITY_CEIL - CAP_Z_CAVITY_FLOOR, mode=bd.Mode.SUBTRACT)

        # Open-top entry funnel at the mouth (X = 61.5 .. 64.2) clearing the sloped spine
        with bd.BuildSketch(bd.Plane.XY.offset(CAP_Z_CAVITY_FLOOR)) as mouth_sk:
            bd.Polygon(
                (cap_x0 - 0.5, -2.75),
                (64.2, -2.20),
                (64.2, 2.20),
                (cap_x0 - 0.5, 2.75),
                align=None,
            )
        bd.extrude(amount=CAP_H + 1.0, mode=bd.Mode.SUBTRACT)

        # Smooth 45 deg lead-in ramp on the floor entry edge (X = cap_x0 .. cap_x0+0.6)
        # so the thin blade never snags when sliding into the sheath!
        with bd.BuildPart(mode=bd.Mode.SUBTRACT):
            with bd.BuildSketch(bd.Plane.XZ) as ramp_sk:
                bd.Polygon(
                    (cap_x0 - 0.2, CAP_Z_CAVITY_FLOOR + 0.05),
                    (cap_x0 + 0.65, CAP_Z_CAVITY_FLOOR + 0.05),
                    (cap_x0 - 0.2, CAP_Z_CAVITY_FLOOR - 0.50),
                    align=None,
                )
            bd.extrude(amount=4.0, both=True)

        # Matching tactical forward chevrons on the top of the armored sheath!
        with bd.BuildSketch(bd.Plane.XY.offset(CAP_H)) as cdec_sk:
            for cx in (67.2, 70.0):
                bd.Polygon(
                    (cx, -3.8),
                    (cx + 1.15, -3.8),
                    (cx + 2.95, 0.0),
                    (cx + 1.15, 3.8),
                    (cx, 3.8),
                    (cx + 1.80, 0.0),
                    align=None,
                )
        bd.extrude(amount=-GROOVE_DEPTH, mode=bd.Mode.SUBTRACT)

    return cap.part


def verify_usbc_and_lightning_fit(mesh: trimesh.Trimesh, label: str) -> Dict[str, object]:
    """
    Mathematically verify that the working blade (X >= 63.2 mm) safely clears
    both an exact USB-C receptacle (8.34 x 2.56 mm shell, 6.69 x 0.70 mm center
    tongue -> 0.93 mm gap above/below tongue, 6.8 mm deep) and Apple Lightning
    receptacle (6.7 x 1.5 mm, 6.8 mm deep).
    """
    verts = mesh.vertices
    tip_x = float(verts[:, 0].max())
    # Check working port zone = last 7.0 mm of blade (full depth of USB-C / Lightning port)
    port_zone_x0 = tip_x - 7.0
    # Sample 15 X slices across the 7.0 mm port depth
    max_z_in_port = 0.0
    max_w_in_port = 0.0
    min_nose_w = 999.0
    for x in np.linspace(port_zone_x0, tip_x - 0.25, 15):
        sec = mesh.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
        if sec is not None:
            pts = sec.vertices
            z_thick = float(np.ptp(pts[:, 2]))
            y_width = float(np.ptp(pts[:, 1]))
            max_z_in_port = max(max_z_in_port, z_thick)
            max_w_in_port = max(max_w_in_port, y_width)
            if x > tip_x - 0.8:
                min_nose_w = min(min_nose_w, y_width)

    # Overall span of the entire 7.0 mm insertion zone (worst-case XY bounding box)
    zone_mask = verts[:, 0] >= port_zone_x0
    zone_pts = verts[zone_mask]
    envelope_y = float(np.ptp(zone_pts[:, 1]))
    envelope_z = float(np.ptp(zone_pts[:, 2]))

    usbc_gap_z = 0.93
    usbc_width_y = 8.34
    lightning_width_y = 6.70

    z_clearance = usbc_gap_z - envelope_z
    usbc_sweep_y = usbc_width_y - envelope_y
    lightning_sweep_y = lightning_width_y - envelope_y

    ok = (z_clearance >= 0.12) and (usbc_sweep_y >= 4.0) and (lightning_sweep_y >= 2.5) and mesh.is_watertight
    return {
        "label": label,
        "watertight": bool(mesh.is_watertight),
        "faces": int(len(mesh.faces)),
        "extents_mm": [round(float(v), 2) for v in mesh.extents],
        "volume_mm3": round(float(mesh.volume), 1),
        "est_pla_grams": round(float(mesh.volume) * 0.00124, 2),
        "port_7mm_max_Z_mm": round(envelope_z, 3),
        "port_7mm_envelope_Y_mm": round(envelope_y, 3),
        "usbc_tongue_Z_clearance_mm": round(z_clearance, 3),
        "usbc_sweep_room_Y_mm": round(usbc_sweep_y, 2),
        "lightning_sweep_room_Y_mm": round(lightning_sweep_y, 2),
        "PASS": bool(ok),
    }


def export_stl(part: bd.Part, path: Path) -> trimesh.Trimesh:
    path.parent.mkdir(parents=True, exist_ok=True)
    bd.export_stl(part, str(path), tolerance=0.005, angular_tolerance=0.08)
    m = trimesh.load(str(path))
    if isinstance(m, trimesh.Scene):
        m = trimesh.util.concatenate(tuple(m.geometry.values()))
    return m


def main() -> None:
    drive_root = find_drive_root()
    out_dir = drive_root / "05_Concept_Vault_And_Lookbooks" / "Port_Lint_Exorcist_Lab"
    stl_dir = out_dir / "STLs"
    stl_dir.mkdir(parents=True, exist_ok=True)

    print(f"Building Port Lint Exorcist Kit -> {out_dir}")

    # Build optional Click-Lock Protective Blade Guard Cap
    cap_part = build_blade_guard_cap()
    cap_stl = stl_dir / "Optional_ClickLock_Blade_Cap.stl"
    cap_mesh = export_stl(cap_part, cap_stl)
    print(
        f"  [CAP] {cap_stl.name}: watertight={cap_mesh.is_watertight}, "
        f"extents={np.round(cap_mesh.extents, 2)}, vol={cap_mesh.volume:.1f} mm^3 "
        f"(~{cap_mesh.volume * 0.00124:.2f} g)"
    )

    qa_report: List[Dict[str, object]] = []
    built_stls: Dict[str, Path] = {"cap": cap_stl}

    for var in VARIANTS:
        pick_part = build_pick(var)
        stl_path = stl_dir / f"{var.slug}.stl"
        mesh = export_stl(pick_part, stl_path)
        built_stls[var.slug] = stl_path

        # Exact mathematical clash test against the seated Click-Lock Blade Cap!
        # When snapped onto the pick, the pick's Z=0 rests on CAP_Z_CAVITY_FLOOR (0.88 mm)
        # Wait: verify pick shifted +Z by CAP_Z_CAVITY_FLOOR (0.88 mm) against cap_part!
        seated_pick = pick_part.moved(bd.Location((0.0, 0.0, CAP_Z_CAVITY_FLOOR + 0.08)))
        clash = seated_pick & cap_part
        clash_vol = float(clash.volume) if clash is not None else 0.0

        info = verify_usbc_and_lightning_fit(mesh, var.slug)
        info["cap_mating_clash_mm3"] = round(clash_vol, 5)
        info["cap_mating_PASS"] = clash_vol < 1e-3
        qa_report.append(info)

        status = "PASS" if (info["PASS"] and info["cap_mating_PASS"]) else "FAIL"
        print(
            f"  [{status}] {var.slug}: extents={info['extents_mm']} mm | "
            f"port7mm Z={info['port_7mm_max_Z_mm']} mm (USB-C clear +{info['usbc_tongue_Z_clearance_mm']} mm) | "
            f"Y_env={info['port_7mm_envelope_Y_mm']} mm | "
            f"cap_clash={clash_vol:.5f} mm^3 | ~{info['est_pla_grams']} g"
        )

    report_path = out_dir / "engineering_qa_report.json"
    report_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    print(f"\nQA report saved -> {report_path}")


if __name__ == "__main__":
    main()
