"""
MW_258 — Lint Slayer Fantasy Sword Charging-Port Pick Kit
=========================================================
100% original, single-color, zero-support, flat-printing miniature fantasy
greatsword EDC keychain tool for safely extracting compacted pocket lint from
USB-C and Apple Lightning charging ports.

Design & Mechanical Highlights:
- Iconic Winged Gothic Paladin Crossguard (33.0 mm span) acts as an ergonomic
  finger-stop and precision pinch bolster while keeping the silhouette unmistakably
  a miniature fantasy relic sword.
- Broad Forged Hilt Plaque (39.0 x 18.0 x 4.4 mm) with medieval cord-wrap side
  notches, 0.85 mm 45 deg CNC-style top bevels, recessed gothic cartouche border,
  and 1.05 mm deep debossed Rockwell Extra Bold forged-steel snarky slogans
  engineered for razor-crisp single-color legibility on a 0.4 mm nozzle.
- Faceted Gothic Diamond Pommel with chamfered octagonal keyring eye.
- Continuous Z = 0 planar bottom from pommel through the 7.0 mm sloped
  case-clearance ricasso spine out to the 0.64 mm working blade tip (exact 4 solid
  layers @ 0.16 mm layer height, 4 continuous wall loops -> maximum flexural strength).
- Two distinct fantasy blade profiles:
    1) Falchion / Khopesh Scoop Hook (70 deg compacted-lint extractor)
    2) Serrated Flamberge Harpoon (staggered micro-barbed fiber & grille catcher)
- Optional Zero-Support Click-Lock Fantasy Scabbard:
    Prints 100% flat with a 6.0 mm flat-bridged blade chamber, 45 deg mouth lead-in
    ramp, medieval chape & collar relief, and compliant throat arms that click onto
    the stepped ricasso collar flush against the winged crossguard (0.00000 mm^3 clash).

Outputs heavy binaries (.stl, .3mf, renders, QA_REPORT.json) exclusively to
Google Drive (`04_MakerWorld_Models/MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick`).
"""

from __future__ import annotations

import json
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import build123d as bd
import numpy as np
import trimesh

from cosplaydad.cad.pack_3mf import PLATE_PRESETS, pack_plates
from cosplaydad.config import find_drive_root


# ---------------------------------------------------------------------------
# Parametric Dimensions (all units in mm)
# ---------------------------------------------------------------------------
FONT_PATH = r"C:\Windows\Fonts\ROCKEB.TTF"  # Rockwell Extra Bold: forged dwarven slab serif
FALLBACK_FONT = r"C:\Windows\Fonts\seguibl.ttf"

# Pommel (X = 0.0 .. 14.5)
POMMEL_TIP_X = 0.0
POMMEL_W = 17.6
POMMEL_NECK_X = 14.2
POMMEL_NECK_W = 13.8

# Keyring eye inside faceted pommel
EYE_CX = 7.4
EYE_LEN = 5.2   # along X
EYE_W = 8.0     # along Y (leaves >= 3.2 mm solid walls)

# Broad forged greatsword hilt plaque (X = 14.2 .. 54.0)
HILT_X0 = 14.2
HILT_X1 = 54.0
HILT_W_REAR = 17.6
HILT_W_FRONT = 18.6
HILT_H = 4.4

# Recessed Gothic plaque frame & debossed snarky text
PLAQUE_X0 = 16.4
PLAQUE_X1 = 51.8
PLAQUE_CX = 0.5 * (PLAQUE_X0 + PLAQUE_X1)  # 34.1
PLAQUE_LEN = PLAQUE_X1 - PLAQUE_X0         # 35.4 mm
PLAQUE_W = 13.4
TEXT_DEPTH = 1.05       # 6-7 layers @ 0.16 mm -> rich single-color shadow contrast
GROOVE_DEPTH = 0.52
GROOVE_WIDTH = 0.65

# Winged Gothic Crossguard — REVERSE-SWEPT (sweeps backward toward grip, ZERO forward horns!)
# Guarantees >= 55 deg unobstructed digging tilt angle even inside thick phone cases!
GUARD_X0 = 52.0
GUARD_W = 26.4          # Y = +/- 13.2 mm compact reverse-swept quillons
GUARD_H = 4.4

# Sleek Narrow Faceted Ricasso Collar in front of crossguard (scabbard latches here!)
RICASSO_X0 = 58.0
RICASSO_X1 = 64.5
RICASSO_W = 11.4        # Y = +/- 5.70 mm (sleek narrow profile — zero case collision!)
RICASSO_H = 4.0
DETENT_X = 62.2
DETENT_Y = RICASSO_W / 2.0  # 5.70
DETENT_DEPTH = 0.58
DETENT_LEN = 2.20

# Sloped Case-Clearance Blade Spine (X = 64.5 .. 73.8 = 9.3 mm generous tapered neck!)
SPINE_START_X = RICASSO_X1   # 64.5
SPINE_END_X = 73.8           # 9.3 mm slender tapered spine clears rugged phone cases at steep angles
SPINE_W_START = 5.2
SPINE_W_END = 2.15
SPINE_H_START = 2.95
SPINE_H_END = 0.78

# Precision USB-C / Lightning Working Blade (X = 73.8 .. 84.8)
BLADE_START_X = SPINE_END_X  # 73.8
BLADE_TIP_X = 84.8           # 11.0 mm insertion reach (20.3 mm unobstructed reach ahead of ricasso!)
BLADE_H_ROOT = 0.78
BLADE_H_TIP = 0.64           # Exact 4 layers @ 0.16 mm; +0.27 mm inside 0.93 mm USB-C gap

# Click-Lock Fantasy Scabbard clearances (zero-support 6.0 mm flat bridge!)
SCAB_XY_CLEAR = 0.24
SCAB_Z_FLOOR = 0.88
SCAB_Z_CEIL = 2.68           # 1.80 mm internal Z height
SCAB_H = 3.80                # 1.12 mm solid top roof


@dataclass(frozen=True)
class SwordVariant:
    slug: str
    title: str
    line1: str
    line2: str
    blade_style: str  # "falchion" or "flamberge"
    font_size_1: float
    font_size_2: float
    line_gap: float = 1.10
    font_path: str = FONT_PATH


VARIANTS: Tuple[SwordVariant, ...] = (
    SwordVariant(
        slug="MW258_SwordA_LintSlayer_Flamberge",
        title="Lint Slayer (Serrated Flamberge Harpoon)",
        line1="LINT",
        line2="SLAYER",
        blade_style="flamberge",
        font_size_1=6.60,
        font_size_2=5.85,
        line_gap=1.05,
    ),
    SwordVariant(
        slug="MW258_SwordB_TheCableWasFine_Falchion",
        title="The Cable Was Fine (Curved Falchion Hook)",
        line1="THE CABLE",
        line2="WAS FINE.",
        blade_style="falchion",
        font_size_1=5.15,
        font_size_2=5.35,
        line_gap=1.20,
    ),
    SwordVariant(
        slug="MW258_SwordC_Plus5ToCharging_Falchion",
        title="+5 To Charging (RPG Relic Falchion Hook)",
        line1="+5 TO",
        line2="CHARGING",
        blade_style="falchion",
        font_size_1=6.20,
        font_size_2=5.15,
        line_gap=1.15,
    ),
    SwordVariant(
        slug="MW258_SwordD_StopWiggling_Falchion",
        title="Stop Wiggling (Curved Falchion Hook)",
        line1="STOP",
        line2="WIGGLING",
        blade_style="falchion",
        font_size_1=6.40,
        font_size_2=5.20,
        line_gap=1.15,
    ),
)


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


def _build_sword_hilt_and_guard() -> bd.Part:
    """
    Build the complete miniature fantasy sword hilt:
    - Faceted Gothic diamond pommel + chamfered octagonal keyring eye
    - Broad forged greatsword hilt with subtle flare & leather-wrap side ribs
    - Dramatic 33.6 mm swept-forward Winged Paladin Crossguard with central diamond boss
    - Stepped octagonal Ricasso Collar with side click-detent pockets for the scabbard
    """
    # 1. Unified main silhouette: Pommel + Broad Hilt + Reverse-Swept Medieval Crossguard
    #    ZERO forward-jutting horns! Guard wings sweep backward toward the grip (-X)
    #    and taper forward like an arrowhead into the slender ricasso & blade!
    upper_hilt = [
        # Faceted Gothic Diamond Pommel
        (0.0, 0.0),
        (1.6, 3.8),
        (6.4, POMMEL_W / 2.0),         # wide diamond apex (8.8)
        (11.4, POMMEL_W / 2.0 - 0.8),  # rear taper (8.0)
        (POMMEL_NECK_X, POMMEL_NECK_W / 2.0),  # pommel collar waist (14.2, 6.9)
        # Broad Forged Greatsword Grip
        (16.6, HILT_W_REAR / 2.0),     # rear grip flare (8.8)
        (50.8, HILT_W_FRONT / 2.0),    # front grip flare (9.3)
        # Reverse-Swept Gothic Sword Crossguard (sweeps BACKWARD, completely clear in front!)
        (52.2, 10.6),                  # smooth concave transition into swept-back quillion
        (51.4, 12.6),                  # sleek rear-swept quillion tip (points toward grip!)
        (54.2, GUARD_W / 2.0),         # faceted guard shoulder crest (13.2)
        (57.4, 10.4),                  # steep forward-inward arrowhead bevel (zero horns!)
        (59.6, 5.7),                   # meets ricasso collar cleanly
        (59.6, 0.0),
    ]
    full_hilt = list(upper_hilt) + [
        (x, -y) for x, y in reversed(upper_hilt) if y > 1e-6
    ]

    with bd.BuildPart() as hp:
        with bd.BuildSketch() as hsk:
            bd.Polygon(*full_hilt, align=None)
            # Round main body corners at 0.80 mm and sharp tips at 0.45 mm so 0.75 mm top
            # chamfer stays 100% watertight 2-manifold (and pocket-friendly!).
            sharp_tips = hsk.vertices().filter_by(
                lambda v: (abs(v.X) < 0.1) or (50.8 < v.X < 52.0 and abs(v.Y) > 12.0)
            )
            body_verts = hsk.vertices().filter_by(
                lambda v: not ((abs(v.X) < 0.1) or (50.8 < v.X < 52.0 and abs(v.Y) > 12.0))
            )
            bd.fillet(body_verts, radius=0.80)
            if len(sharp_tips) > 0:
                bd.fillet(sharp_tips, radius=0.45)
        bd.extrude(amount=HILT_H)

        # Crisp 0.75 mm 45 deg top perimeter chamfer (catches light like forged steel!)
        top_e = hp.edges().filter_by(lambda e: abs(e.center().Z - HILT_H) < 0.05)
        bd.chamfer(top_e, length=0.75)

        # Subtle 0.28 mm bottom anti-elephant-foot relief chamfer on hilt & crossguard
        bot_e = hp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05)
        bd.chamfer(bot_e, length=0.28)

        # 2. Add Sleek Narrow Faceted Ricasso Collar (X = 56.0 .. 64.5, W = 11.4, H = 4.0)
        #    Tapers cleanly forward at 45 deg into the slender blade spine!
        with bd.BuildPart() as ric:
            ric_pts = [
                (56.0, -RICASSO_W / 2.0),
                (RICASSO_X1 - 1.1, -RICASSO_W / 2.0),
                (RICASSO_X1, -3.6),
                (RICASSO_X1, 3.6),
                (RICASSO_X1 - 1.1, RICASSO_W / 2.0),
                (56.0, RICASSO_W / 2.0),
            ]
            with bd.BuildSketch(bd.Plane.XY) as rsk:
                bd.Polygon(*ric_pts, align=None)
                bd.fillet(rsk.vertices().filter_by(lambda v: v.X > 60.0), radius=0.55)
            bd.extrude(amount=RICASSO_H)
            ric_top = ric.edges().filter_by(
                lambda e: abs(e.center().Z - RICASSO_H) < 0.05 and e.center().X > 60.0
            )
            if len(ric_top) > 0:
                bd.chamfer(ric_top, length=0.45)
        bd.insert(ric.part) if hasattr(bd, "insert") else bd.add(ric.part)

        # 3. Chamfered Gothic Keyring Eye in the Pommel (X = 4.8 .. 10.0, Y = +/- 4.0)
        eye_pts = _octa_rect(EYE_CX, 0.0, EYE_LEN, EYE_W, cham=1.5)
        with bd.BuildSketch(bd.Plane.XY) as esk:
            bd.Polygon(*eye_pts, align=None)
            bd.fillet(esk.vertices(), radius=0.55)
        bd.extrude(amount=HILT_H + 1.0, mode=bd.Mode.SUBTRACT)

        eye_top = hp.edges().filter_by(
            lambda e: abs(e.center().Z - HILT_H) < 0.05
            and (EYE_CX - EYE_LEN / 2.0 - 0.3) < e.center().X < (EYE_CX + EYE_LEN / 2.0 + 0.3)
            and abs(e.center().Y) < (EYE_W / 2.0 + 0.3)
        )
        if len(eye_top) > 0:
            bd.chamfer(eye_top, length=0.38)
        eye_bot = hp.edges().filter_by(
            lambda e: abs(e.center().Z) < 0.05
            and (EYE_CX - EYE_LEN / 2.0 - 0.3) < e.center().X < (EYE_CX + EYE_LEN / 2.0 + 0.3)
            and abs(e.center().Y) < (EYE_W / 2.0 + 0.3)
        )
        if len(eye_bot) > 0:
            bd.chamfer(eye_bot, length=0.25)

        # 4. Medieval Leather-Wrap / Cord-Binding Grip Notches along hilt edges (4 per end!)
        with bd.BuildSketch(bd.Plane.XY) as wrap_sk:
            for side in (-1.0, 1.0):
                for wx in (19.5, 22.4, 25.3, 42.8, 45.7, 48.6):
                    # Interpolate exact hilt half-width at wx
                    t = (wx - 16.6) / (51.8 - 16.6)
                    hy = 0.5 * (HILT_W_REAR + t * (HILT_W_FRONT - HILT_W_REAR))
                    with bd.Locations((wx, side * (hy + 0.12))):
                        bd.Polygon(
                            (-0.80, 0.0),
                            (0.80, 0.0),
                            (0.30, -side * 0.72),
                            (-0.30, -side * 0.72),
                            align=None,
                        )
        bd.extrude(amount=HILT_H + 0.5, mode=bd.Mode.SUBTRACT)

        # 5. Scabbard Click-Detent Pockets on Ricasso Collar Sides (X = DETENT_X, Y = +/- 6.70)
        with bd.BuildSketch(bd.Plane.XY) as det_sk:
            for side in (-1.0, 1.0):
                with bd.Locations((DETENT_X, side * DETENT_Y)):
                    bd.Polygon(
                        (-DETENT_LEN / 2.0, side * 0.3),
                        (DETENT_LEN / 2.0, side * 0.3),
                        (DETENT_LEN / 2.0 - 0.50, -side * DETENT_DEPTH),
                        (-DETENT_LEN / 2.0 + 0.50, -side * DETENT_DEPTH),
                        align=None,
                    )
        bd.extrude(amount=RICASSO_H + 0.5, mode=bd.Mode.SUBTRACT)

        # 6. Engraved Gothic Architectural Top Relief (0.52 mm crisp shadow inlays!)
        with bd.BuildSketch(bd.Plane.XY.offset(HILT_H)) as decor_sk:
            # Elongated Gothic shield/octagonal pinstripe frame around the hilt slogan
            outer_pts = _octa_rect(PLAQUE_CX, 0.0, PLAQUE_LEN + 1.4, PLAQUE_W + 1.3, cham=2.4)
            inner_pts = _octa_rect(
                PLAQUE_CX,
                0.0,
                PLAQUE_LEN + 1.4 - 2.0 * GROOVE_WIDTH,
                PLAQUE_W + 1.3 - 2.0 * GROOVE_WIDTH,
                cham=2.1,
            )
            bd.Polygon(*outer_pts, align=None)
            bd.Polygon(*inner_pts, align=None, mode=bd.Mode.SUBTRACT)

            # Iconic Crossguard Central Diamond Jewel Rune (X = 55.6, Y = 0)
            dia_outer = [(53.2, 0.0), (55.6, 3.2), (58.0, 0.0), (55.6, -3.2)]
            dia_inner = [(54.4, 0.0), (55.6, 1.6), (56.8, 0.0), (55.6, -1.6)]
            bd.Polygon(*dia_outer, align=None)
            bd.Polygon(*dia_inner, align=None, mode=bd.Mode.SUBTRACT)

            # Swept-Back Wing Fuller Grooves tracing along the reverse-swept guard shoulders!
            for side in (-1.0, 1.0):
                wing_flute = [
                    (56.0, side * 4.4),
                    (57.2, side * 4.4),
                    (54.8, side * 11.4),
                    (53.6, side * 11.0),
                ]
                bd.Polygon(*wing_flute, align=None)

            # Decorative medieval collar groove flanking pommel neck
            bd.Polygon(
                (13.6, -4.6), (14.5, -4.6), (14.5, 4.6), (13.6, 4.6), align=None
            )

        bd.extrude(amount=-GROOVE_DEPTH, mode=bd.Mode.SUBTRACT)

        # Central blade fuller groove carved into the top of the sleek Ricasso Collar
        with bd.BuildSketch(bd.Plane.XY.offset(RICASSO_H)) as rdec_sk:
            bd.Polygon(
                (59.4, -0.95),
                (63.4, -0.60),
                (64.1, 0.0),
                (63.4, 0.60),
                (59.4, 0.95),
                align=None,
            )
        bd.extrude(amount=-0.48, mode=bd.Mode.SUBTRACT)

    return hp.part


def _cut_hilt_text(hilt: bd.Part, variant: SwordVariant) -> bd.Part:
    """Deboss crisp, deep, single-color-legible 2-line forged typography into the sword hilt."""
    fpath = variant.font_path if Path(variant.font_path).exists() else FALLBACK_FONT

    with bd.BuildSketch() as s1:
        bd.Text(variant.line1, font_size=variant.font_size_1, font_path=fpath)
    bb1 = s1.sketch.bounding_box()
    h1 = bb1.size.Y

    with bd.BuildSketch() as s2:
        bd.Text(variant.line2, font_size=variant.font_size_2, font_path=fpath)
    bb2 = s2.sketch.bounding_box()
    h2 = bb2.size.Y

    total_h = h1 + variant.line_gap + h2
    y1_center = (total_h / 2.0) - (h1 / 2.0)
    y2_center = -(total_h / 2.0) + (h2 / 2.0)

    max_w = max(bb1.size.X, bb2.size.X)
    avail_w = PLAQUE_LEN - 1.2
    avail_h = PLAQUE_W - 1.2
    if max_w > avail_w or total_h > avail_h:
        raise ValueError(
            f"Text '{variant.line1} / {variant.line2}' ({max_w:.2f} x {total_h:.2f} mm) "
            f"exceeds sword hilt plaque ({avail_w:.2f} x {avail_h:.2f} mm)!"
        )

    with bd.BuildPart() as text_cut:
        with bd.BuildSketch(bd.Plane.XY.offset(HILT_H + 0.05)):
            with bd.Locations((PLAQUE_CX - bb1.center().X, y1_center - bb1.center().Y)):
                bd.Text(variant.line1, font_size=variant.font_size_1, font_path=fpath)
            with bd.Locations((PLAQUE_CX - bb2.center().X, y2_center - bb2.center().Y)):
                bd.Text(variant.line2, font_size=variant.font_size_2, font_path=fpath)
        bd.extrude(amount=-(TEXT_DEPTH + 0.05))

    return hilt - text_cut.part


def _build_sword_blade(blade_style: str) -> bd.Part:
    """
    Build the continuous Z = 0 sloped case-clearance ricasso spine + precision
    USB-C / Lightning fantasy sword blade ('falchion' scoop hook or 'flamberge' harpoon).
    """
    if blade_style == "falchion":
        # Curved Fantasy Khopesh / Falchion Lint-Scoop Hook (70 deg positive lint catch)
        pts = [
            (62.8, -SPINE_W_START / 2.0),
            (SPINE_START_X, -SPINE_W_START / 2.0),
            (SPINE_END_X, -SPINE_W_END / 2.0),      # (73.8, -1.075)
            (79.3, -0.82),
            (81.3, -0.76),
            (83.0, -0.15),
            (84.4, 1.15),
            (84.8, 2.28),
            (83.9, 2.86),                           # rounded atraumatic falchion nose!
            (83.0, 2.54),
            (82.3, 1.58),                           # crisp ~70 deg lint-scoop cove
            (81.1, 0.90),
            (79.8, 0.84),
            (SPINE_END_X, SPINE_W_END / 2.0),
            (SPINE_START_X, SPINE_W_START / 2.0),
            (62.8, SPINE_W_START / 2.0),
        ]
        fillet_r = 0.30
    elif blade_style == "flamberge":
        # Symmetrical Dark-Fantasy Serrated Flamberge Broadsword Lint Harpoon
        pts = [
            (62.8, -SPINE_W_START / 2.0),
            (SPINE_START_X, -SPINE_W_START / 2.0),
            (SPINE_END_X, -SPINE_W_END / 2.0),      # (73.8, -1.075)
            (76.7, -0.84),
            # Lower flamberge barb 1
            (77.05, -1.46),
            (79.1, -0.80),
            # Lower flamberge barb 2
            (80.1, -0.76),
            (80.45, -1.36),
            (82.4, -0.68),
            # Rounded atraumatic greatsword tip (0.94 mm wide -> clean 2-perimeter 0.4mm print)
            (84.2, -0.47),
            (84.9, 0.0),
            (84.2, 0.47),
            # Upper flamberge barb 2 (staggered forward for spine strength)
            (83.0, 0.65),
            (81.35, 1.32),
            (81.0, 0.72),
            # Upper flamberge barb 1
            (79.9, 0.78),
            (78.15, 1.42),
            (77.8, 0.84),
            (SPINE_END_X, SPINE_W_END / 2.0),
            (SPINE_START_X, SPINE_W_START / 2.0),
            (62.8, SPINE_W_START / 2.0),
        ]
        fillet_r = 0.18
    else:
        raise ValueError(f"Unknown blade_style: {blade_style}")

    with bd.BuildPart() as blade_raw:
        with bd.BuildSketch() as bsk:
            bd.Polygon(*pts, align=None)
            tip_verts = bsk.vertices().filter_by(lambda v: v.X > 63.8)
            bd.fillet(tip_verts, radius=fillet_r)
        bd.extrude(amount=4.5)

    # Exact XZ thickness profile envelope:
    #   X = 62.2..64.5 : 2.95 mm (clean union inside sleek ricasso collar)
    #   X = 64.5..73.8 : linear ramp 2.95 -> 0.78 mm (9.3 mm generous case-clearance spine)
    #   X = 73.8..80.3 : micro-taper 0.78 -> 0.64 mm
    #   X = 80.3..87.0 : flat 0.64 mm working tip (exact 4 layers @ 0.16 mm!)
    profile_xz = [
        (62.2, 0.0),
        (87.0, 0.0),
        (87.0, BLADE_H_TIP),
        (80.3, BLADE_H_TIP),
        (SPINE_END_X, BLADE_H_ROOT),
        (SPINE_START_X, SPINE_H_START),
        (62.2, SPINE_H_START),
    ]
    with bd.BuildPart() as z_env:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*profile_xz, align=None)
        bd.extrude(amount=10.0, both=True)

    return blade_raw.part & z_env.part


def build_sword(variant: SwordVariant) -> bd.Part:
    """Assemble a complete watertight single-piece MW_258 Lint Slayer fantasy sword."""
    hilt = _build_sword_hilt_and_guard()
    hilt = _cut_hilt_text(hilt, variant)
    blade = _build_sword_blade(variant.blade_style)
    combined = hilt + blade

    bb = combined.bounding_box()
    if abs(bb.min.Z) > 1e-6:
        combined = combined.moved(bd.Location((0, 0, -bb.min.Z)))
    return combined


def build_fantasy_scabbard() -> bd.Part:
    """
    Build the optional zero-support, flat-printed Click-Lock Fantasy Sword Scabbard.
    Locks directly onto the sleek narrow Ricasso Collar (DETENT_X = 62.2, Y = +/- 5.70)
    right ahead of the reverse-swept crossguard.
    """
    scab_x0 = 69.2      # enclosed scabbard throat entry
    scab_x1 = 89.2      # pointed medieval chape apex
    arm_x0 = 60.2       # tip of compliant ricasso latch arms (DETENT_X = 62.2)

    inner_y = (RICASSO_W / 2.0) + SCAB_XY_CLEAR   # 5.94 mm
    outer_y = inner_y + 1.65                      # 7.59 mm (sleek 15.18 mm throat width!)
    nub_tip_y = (RICASSO_W / 2.0) - 0.34          # 5.36 mm (detent floor is 5.12 mm)

    # Seamless tapered armored medieval scabbard + stress-relieved throat latch arms
    upper_body = [
        (scab_x0, 0.0),
        (scab_x0, inner_y),
        (DETENT_X + 0.95, inner_y),
        (DETENT_X + 0.30, nub_tip_y),
        (DETENT_X - 0.30, nub_tip_y),
        (DETENT_X - 0.95, inner_y),
        (arm_x0 + 0.40, inner_y + 0.20),
        (arm_x0, inner_y + 0.80),
        (arm_x0 + 0.65, outer_y),
        (73.4, outer_y),        # armored scabbard throat locket
        (85.2, 5.2),            # sleek tapered scabbard body
        (scab_x1, 0.0),         # pointed Gothic sword chape tip!
    ]
    full_poly = list(upper_body) + [
        (x, -y) for x, y in reversed(upper_body) if y > 1e-6
    ]

    with bd.BuildPart() as sc:
        with bd.BuildSketch() as ssk:
            bd.Polygon(*full_poly, align=None)
            # Keep 2D fillet radius (0.85) strictly > 3D top chamfer (0.55) so inner
            # chamfer arcs never collapse to zero-radius poles!
            fillet_verts = ssk.vertices().filter_by(
                lambda v: (v.X > 71.5)
                or (abs(v.X - scab_x0) < 0.2 and abs(abs(v.Y) - inner_y) < 0.2)
            )
            bd.fillet(fillet_verts, radius=0.85)
        bd.extrude(amount=SCAB_H)

        # Matching 45 deg top armored bevel & subtle bottom anti-elephant-foot chamfer
        top_e = sc.edges().filter_by(lambda e: abs(e.center().Z - SCAB_H) < 0.05)
        bd.chamfer(top_e, length=0.55)
        bot_e = sc.edges().filter_by(lambda e: abs(e.center().Z) < 0.05)
        bd.chamfer(bot_e, length=0.25)

        # Internal flat-bridged blade chamber (6.0 mm span -> clean zero-support bridge!)
        cav_y_min = -2.35
        cav_y_max = 3.65
        with bd.BuildSketch(bd.Plane.XY.offset(SCAB_Z_FLOOR)):
            bd.Polygon(
                (scab_x0 - 0.5, cav_y_min),
                (86.2, cav_y_min),
                (86.2, cav_y_max),
                (scab_x0 - 0.5, cav_y_max),
                align=None,
            )
        bd.extrude(amount=SCAB_Z_CEIL - SCAB_Z_FLOOR, mode=bd.Mode.SUBTRACT)

        # Open-top funnel entry notch at throat mouth (X = 68.9 .. 72.2) clearing sloped spine
        with bd.BuildSketch(bd.Plane.XY.offset(SCAB_Z_FLOOR)):
            bd.Polygon(
                (scab_x0 - 0.5, -2.65),
                (72.2, -2.10),
                (72.2, 2.10),
                (scab_x0 - 0.5, 2.65),
                align=None,
            )
        bd.extrude(amount=SCAB_H + 1.0, mode=bd.Mode.SUBTRACT)

        # Smooth 45 deg internal floor lead-in ramp so thin blade never snags
        with bd.BuildPart(mode=bd.Mode.SUBTRACT):
            with bd.BuildSketch(bd.Plane.XZ):
                bd.Polygon(
                    (scab_x0 - 0.2, SCAB_Z_FLOOR + 0.05),
                    (scab_x0 + 0.65, SCAB_Z_FLOOR + 0.05),
                    (scab_x0 - 0.2, SCAB_Z_FLOOR - 0.50),
                    align=None,
                )
            bd.extrude(amount=4.0, both=True)

        # Engraved Medieval Scabbard Relief: throat V-chevron collar + central chape fuller!
        with bd.BuildSketch(bd.Plane.XY.offset(SCAB_H)):
            bd.Polygon(
                (73.8, -4.6),
                (74.9, -4.6),
                (76.8, 0.0),
                (74.9, 4.6),
                (73.8, 4.6),
                (75.7, 0.0),
                align=None,
            )
            bd.Polygon(
                (78.4, -1.10),
                (85.2, -0.52),
                (86.4, 0.0),
                (85.2, 0.52),
                (78.4, 1.10),
                align=None,
            )
        bd.extrude(amount=-GROOVE_DEPTH, mode=bd.Mode.SUBTRACT)

    return sc.part


def verify_usbc_and_lightning_fit(mesh: trimesh.Trimesh, label: str) -> Dict[str, object]:
    """Verify exact USB-C (8.34x2.56, 0.93mm tongue gap) & Lightning (6.7x1.5) clearances."""
    verts = mesh.vertices
    tip_x = float(verts[:, 0].max())
    port_zone_x0 = tip_x - 7.0
    zone_pts = verts[verts[:, 0] >= port_zone_x0]
    envelope_y = float(np.ptp(zone_pts[:, 1]))
    envelope_z = float(np.ptp(zone_pts[:, 2]))

    usbc_gap_z = 0.93
    z_clearance = usbc_gap_z - envelope_z
    usbc_sweep_y = 8.34 - envelope_y
    lightning_sweep_y = 6.70 - envelope_y

    ok = (
        z_clearance >= 0.12
        and usbc_sweep_y >= 4.0
        and lightning_sweep_y >= 2.5
        and mesh.is_watertight
    )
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
    mw_dir = drive_root / "04_MakerWorld_Models" / "MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick"
    stl_dir = mw_dir / "05_Final_STL_Under500k"
    mf_dir = mw_dir / "06_Bambu_3MF_Profile"
    ren_dir = mw_dir / "02_Paint_And_Finish_Concepts"
    for d in (stl_dir, mf_dir, ren_dir):
        d.mkdir(parents=True, exist_ok=True)

    print(f"Building MW_258 Lint Slayer Fantasy Sword Kit -> {mw_dir}")

    scab_part = build_fantasy_scabbard()
    scab_stl = stl_dir / "MW258_Optional_ClickLock_Fantasy_Scabbard.stl"
    scab_mesh = export_stl(scab_part, scab_stl)
    print(
        f"  [SCABBARD] {scab_stl.name}: watertight={scab_mesh.is_watertight}, "
        f"extents={np.round(scab_mesh.extents, 2)}, vol={scab_mesh.volume:.1f} mm^3 "
        f"(~{scab_mesh.volume * 0.00124:.2f} g)"
    )

    qa_report: List[Dict[str, object]] = []
    built_stls: Dict[str, Path] = {"scabbard": scab_stl}

    for var in VARIANTS:
        sword_part = build_sword(var)
        stl_path = stl_dir / f"{var.slug}.stl"
        mesh = export_stl(sword_part, stl_path)
        built_stls[var.slug] = stl_path

        # Exact mathematical clash check: seated sword inside scabbard (Z + SCAB_Z_FLOOR + 0.08)
        seated = sword_part.moved(bd.Location((0.0, 0.0, SCAB_Z_FLOOR + 0.08)))
        clash = seated & scab_part
        clash_vol = float(clash.volume) if clash is not None else 0.0

        info = verify_usbc_and_lightning_fit(mesh, var.slug)
        info["scabbard_mating_clash_mm3"] = round(clash_vol, 5)
        info["scabbard_mating_PASS"] = clash_vol < 1e-3
        qa_report.append(info)

        status = "PASS" if (info["PASS"] and info["scabbard_mating_PASS"]) else "FAIL"
        print(
            f"  [{status}] {var.slug}: extents={info['extents_mm']} mm | "
            f"port7mm Z={info['port_7mm_max_Z_mm']} mm (USB-C clear +{info['usbc_tongue_Z_clearance_mm']} mm) | "
            f"Y_env={info['port_7mm_envelope_Y_mm']} mm | "
            f"scab_clash={clash_vol:.5f} mm^3 | ~{info['est_pla_grams']} g"
        )

    # Save QA report
    qa_payload = {
        "model_id": "MW_258",
        "title": "Lint Slayer Fantasy Sword Charging-Port Pick Kit",
        "scabbard": {
            "file": scab_stl.name,
            "watertight": bool(scab_mesh.is_watertight),
            "extents_mm": [round(float(v), 2) for v in scab_mesh.extents],
            "est_pla_grams": round(float(scab_mesh.volume) * 0.00124, 2),
        },
        "swords": qa_report,
        "all_pass": all(r["PASS"] and r["scabbard_mating_PASS"] for r in qa_report),
    }
    (mw_dir / "QA_REPORT.json").write_text(json.dumps(qa_payload, indent=2), encoding="utf-8")

    # Pack ONE canonical 3-plate single-color Bambu Studio .3mf & run mandatory 3D plate audit!
    ov = dict(PLATE_PRESETS["zero_support"])
    ov["wall_loops"] = "4"
    ov["sparse_infill_density"] = "20%"
    color = "#6E7682"  # Forged Steel / Silk Silver single color

    sA = built_stls["MW258_SwordA_LintSlayer_Flamberge"]
    sB = built_stls["MW258_SwordB_TheCableWasFine_Falchion"]
    sC = built_stls["MW258_SwordC_Plus5ToCharging_Falchion"]
    sD = built_stls["MW258_SwordD_StopWiggling_Falchion"]

    # Temporary distinct STL copies for multi-scabbard plates so each scabbard is its own clickable object
    scab_copies = [mf_dir / f"_tmp_scabbard_{i}.stl" for i in (2, 3, 4)]
    for cp in scab_copies:
        shutil.copy2(scab_stl, cp)
    scab2, scab3, scab4 = scab_copies

    canonical_3mf = mf_dir / "MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick.3mf"
    try:
        # Plate 1: Every type together on one plate (all 4 swords + 4 matching scabbards)
        plate1_objs = [
            (sA,       "SwordA_LintSlayer_Flamberge",      88.0,  54.0, ov, 1, color),
            (sB,       "SwordB_TheCableWasFine_Falchion",  88.0, 102.0, ov, 1, color),
            (sC,       "SwordC_Plus5ToCharging_Falchion",  88.0, 150.0, ov, 1, color),
            (sD,       "SwordD_StopWiggling_Falchion",     88.0, 198.0, ov, 1, color),
            (scab_stl, "ClickLock_Fantasy_Scabbard_1",    184.0,  54.0, ov, 1, color),
            (scab2,    "ClickLock_Fantasy_Scabbard_2",    184.0, 102.0, ov, 1, color),
            (scab3,    "ClickLock_Fantasy_Scabbard_3",    184.0, 150.0, ov, 1, color),
            (scab4,    "ClickLock_Fantasy_Scabbard_4",    184.0, 198.0, ov, 1, color),
        ]
        # Plates 2-5: Bambu Handy phone-print solo plates (1 single design + its scabbard per plate)
        plate2_objs = [
            (sA,       "SwordA_LintSlayer_Flamberge",      96.0, 128.0, ov, 1, color),
            (scab_stl, "ClickLock_Fantasy_Scabbard",      182.0, 128.0, ov, 1, color),
        ]
        plate3_objs = [
            (sB,       "SwordB_TheCableWasFine_Falchion",  96.0, 128.0, ov, 1, color),
            (scab_stl, "ClickLock_Fantasy_Scabbard",      182.0, 128.0, ov, 1, color),
        ]
        plate4_objs = [
            (sC,       "SwordC_Plus5ToCharging_Falchion",  96.0, 128.0, ov, 1, color),
            (scab_stl, "ClickLock_Fantasy_Scabbard",      182.0, 128.0, ov, 1, color),
        ]
        plate5_objs = [
            (sD,       "SwordD_StopWiggling_Falchion",     96.0, 128.0, ov, 1, color),
            (scab_stl, "ClickLock_Fantasy_Scabbard",      182.0, 128.0, ov, 1, color),
        ]
        pack_plates(
            [
                ("Plate 1 - ALL 4 DESIGNS + 4 Scabbards (Full Pack)", color, 1, plate1_objs),
                ("Plate 2 - LINT SLAYER (Flamberge) + Scabbard", color, 1, plate2_objs),
                ("Plate 3 - THE CABLE WAS FINE. (Falchion) + Scabbard", color, 1, plate3_objs),
                ("Plate 4 - +5 TO CHARGING (Falchion) + Scabbard", color, 1, plate4_objs),
                ("Plate 5 - STOP WIGGLING (Falchion) + Scabbard", color, 1, plate5_objs),
            ],
            filaments=[color],
            out_path=canonical_3mf,
            title="MW_258 Lint Slayer Fantasy Sword Port Pick Kit (5 Plates, 1 Color, 0.16mm)",
            run_audit=False,
        )
    finally:
        for cp in scab_copies:
            if cp.exists():
                cp.unlink()

    # Patch global Bambu Studio project_settings.config so layer_height=0.16,
    # initial_layer_print_height=0.16 (exact 4x0.16=0.64mm tip!), wall_loops=4,
    # sparse_infill_density=20%, wall_generator=arachne, enable_support=0!
    tmp_zip = canonical_3mf.with_suffix(".3mf.tmp")
    with zipfile.ZipFile(canonical_3mf, "r") as zin, zipfile.ZipFile(
        tmp_zip, "w", compression=zipfile.ZIP_DEFLATED
    ) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "Metadata/project_settings.config":
                cfg = json.loads(data.decode("utf-8"))
                cfg["layer_height"] = "0.16"
                cfg["initial_layer_print_height"] = "0.16"
                cfg["wall_loops"] = "4"
                cfg["sparse_infill_density"] = "20%"
                cfg["wall_generator"] = "arachne"
                cfg["enable_support"] = "0"
                cfg["brim_type"] = "no_brim"
                if isinstance(cfg.get("filament_colour"), list):
                    cfg["filament_colour"] = [color] * len(cfg["filament_colour"])
                data = json.dumps(cfg, indent=4).encode("utf-8")
            zout.writestr(item, data)
    shutil.move(str(tmp_zip), str(canonical_3mf))

    # Run mandatory 3D Build-Plate Audit on the final patched .3mf!
    from cosplaydad.cad import plate_audit
    plate_audit.audit_3mf(canonical_3mf)

    print(f"\nMW_258 canonical 3-plate .3mf ready -> {canonical_3mf}")


if __name__ == "__main__":
    main()
